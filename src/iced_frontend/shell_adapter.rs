use alacritty_terminal::event_loop::{EventLoopSender, Msg};
use mytthy::completion::{Candidate, Request as CompletionRequest};
use std::{
    fs::{self, File, OpenOptions},
    io::{self, Read, Write},
    os::{
        fd::AsRawFd,
        unix::{
            fs::{DirBuilderExt, OpenOptionsExt},
            net::{UnixListener, UnixStream},
        },
    },
    path::PathBuf,
    sync::{
        Arc, Mutex,
        atomic::{AtomicBool, Ordering},
        mpsc,
    },
    thread,
    time::{Duration, Instant},
};

const COMPLETION_TIMEOUT: Duration = Duration::from_secs(5);

#[derive(Clone)]
pub(super) enum Event {
    Changed,
    Completed {
        request: CompletionRequest,
        result: Result<Vec<Candidate>, String>,
    },
    Submitted {
        generation: u64,
        result: Result<(), String>,
    },
}

pub(super) struct Prepared {
    root: PathBuf,
    listener: UnixListener,
    wake: String,
}

impl Prepared {
    pub fn new() -> io::Result<Self> {
        let mut random = [0_u8; 16];
        File::open("/dev/urandom")?.read_exact(&mut random)?;
        let token: String = random.iter().map(|byte| format!("{byte:02x}")).collect();
        let root = std::env::temp_dir().join(format!("mytthy-input-{token}"));
        fs::DirBuilder::new().mode(0o700).create(&root)?;
        let result = (|| {
            fs::write(root.join(".zshenv"), include_str!("zsh/.zshenv"))?;
            fs::write(root.join(".zshrc"), include_str!("zsh/.zshrc"))?;
            fs::write(
                root.join("integration.zsh"),
                include_str!("zsh/integration.zsh"),
            )?;
            let listener = UnixListener::bind(root.join("socket"))?;
            listener.set_nonblocking(true)?;
            Ok(Self {
                root: root.clone(),
                listener,
                wake: format!("\x1b[mytthy-{token}~"),
            })
        })();
        if result.is_err() {
            let _ = fs::remove_dir_all(root);
        }
        result
    }

    pub fn environment(&self) -> Vec<(String, String)> {
        let mut env = vec![
            ("ZDOTDIR".into(), self.root.to_string_lossy().into_owned()),
            (
                "MYTTHY_INPUT_SOCKET".into(),
                self.root.join("socket").to_string_lossy().into_owned(),
            ),
            ("MYTTHY_INPUT_WAKE".into(), self.wake.clone()),
        ];
        if let Some(path) = std::env::var_os("ZDOTDIR") {
            env.push((
                "MYTTHY_USER_ZDOTDIR".into(),
                path.to_string_lossy().into_owned(),
            ));
        }
        env
    }

    pub fn start(
        self,
        master: File,
        pid: u32,
        sender: EventLoopSender,
        notify: impl Fn(Event) + Send + 'static,
    ) -> io::Result<Handle> {
        let (requests, receiver) = mpsc::channel();
        let shared = Arc::new(Shared {
            master,
            pid: pid as i32,
            state: Mutex::new(State::default()),
            stopped: AtomicBool::new(false),
        });
        let worker = Arc::clone(&shared);
        thread::Builder::new()
            .name("Zsh input adapter".into())
            .spawn(move || {
                self.run(&worker, receiver, sender, &notify);
                worker.stopped.store(true, Ordering::Release);
                let pending = worker.state.lock().unwrap().inflight.take();
                worker.state.lock().unwrap().prompt = None;
                if let Some(generation) = pending {
                    notify(Event::Submitted {
                        generation,
                        result: Err(
                            "Shell input channel closed before submission was acknowledged".into(),
                        ),
                    });
                }
                if let Some(request) = worker.state.lock().unwrap().completion.take() {
                    notify(Event::Completed {
                        request,
                        result: Err("Shell completion channel closed".into()),
                    });
                }
                notify(Event::Changed);
            })?;
        Ok(Handle { shared, requests })
    }

    fn run(
        self,
        shared: &Shared,
        requests: mpsc::Receiver<Work>,
        sender: EventLoopSender,
        notify: &impl Fn(Event),
    ) {
        let mut stream = None;
        let mut received = Vec::new();
        let mut last_ready = None;
        let mut pending_file = None;
        while !shared.stopped.load(Ordering::Acquire) {
            if stream.is_none() {
                match self.listener.accept() {
                    Ok((socket, _)) if trusted_peer(&socket, shared.pid) => {
                        if socket.set_nonblocking(true).is_err() {
                            break;
                        }
                        stream = Some(socket);
                    }
                    Ok(_) => {}
                    Err(error) if error.kind() == io::ErrorKind::WouldBlock => {}
                    Err(_) => break,
                }
            }
            if let Some(socket) = &mut stream {
                let mut bytes = [0_u8; 256];
                loop {
                    match socket.read(&mut bytes) {
                        Ok(0) => return,
                        Ok(length) => {
                            received.extend_from_slice(&bytes[..length]);
                            if received.len() > 4096 {
                                return;
                            }
                            while let Some(end) = received.iter().position(|byte| *byte == b'\n') {
                                let record: Vec<_> = received.drain(..=end).collect();
                                if let Some((kind, id)) = std::str::from_utf8(&record)
                                    .ok()
                                    .and_then(|text| text.trim().split_once(' '))
                                    .filter(|(kind, _)| *kind == "C" || *kind == "E")
                                    .and_then(|(kind, id)| {
                                        id.parse::<u64>().ok().map(|id| (kind, id))
                                    })
                                {
                                    let request = {
                                        let mut state = shared.state.lock().unwrap();
                                        if state
                                            .completion
                                            .as_ref()
                                            .is_some_and(|request| request.id == id)
                                        {
                                            state.completion.take()
                                        } else {
                                            None
                                        }
                                    };
                                    if let Some(request) = request {
                                        let result = if kind == "C"
                                            && shared.prompt() == Some(request.generation)
                                        {
                                            read_candidates(
                                                &self.root.join(format!("candidates-{id}")),
                                                &request,
                                            )
                                            .map_err(|error| error.to_string())
                                        } else {
                                            Err("The shell prompt changed during completion".into())
                                        };
                                        notify(Event::Completed { request, result });
                                    }
                                    let _ =
                                        fs::remove_file(self.root.join(format!("complete-{id}")));
                                    let _ =
                                        fs::remove_file(self.root.join(format!("candidates-{id}")));
                                    continue;
                                }
                                if process_record(shared, &record, notify)
                                    && let Some(path) = pending_file.take()
                                {
                                    let _ = fs::remove_file(path);
                                }
                            }
                        }
                        Err(error) if error.kind() == io::ErrorKind::WouldBlock => break,
                        Err(error) if error.kind() == io::ErrorKind::Interrupted => continue,
                        Err(_) => return,
                    }
                }
            }
            while let Ok(work) = requests.try_recv() {
                let request = match work {
                    Work::Submit(request) => request,
                    Work::Complete(request) => {
                        if let Err(error) =
                            self.queue_completion(shared, stream.as_mut(), &sender, &request)
                        {
                            let mut state = shared.state.lock().unwrap();
                            if state
                                .completion
                                .as_ref()
                                .is_some_and(|pending| pending.id == request.id)
                            {
                                state.completion = None;
                            }
                            drop(state);
                            notify(Event::Completed {
                                request,
                                result: Err(error.to_string()),
                            });
                        }
                        continue;
                    }
                };
                let result = self.queue(shared, stream.as_mut(), &sender, &request);
                match result {
                    Ok(path) => pending_file = Some(path),
                    Err(error) => {
                        {
                            let mut state = shared.state.lock().unwrap();
                            if state.inflight == Some(request.generation) {
                                state.inflight = None;
                            }
                        }
                        notify(Event::Submitted {
                            generation: request.generation,
                            result: Err(error.to_string()),
                        });
                    }
                }
            }
            let expired = shared
                .state
                .lock()
                .unwrap()
                .expired_completion(Instant::now());
            if let Some(request) = expired {
                let _ = fs::remove_file(self.root.join(format!("complete-{}", request.id)));
                let _ = fs::remove_file(self.root.join(format!("candidates-{}", request.id)));
                notify(Event::Completed {
                    request,
                    result: Err("Completion timed out after 5 seconds. Press Ctrl+C if the shell remains busy.".into()),
                });
            }
            let ready = shared.prompt();
            if ready != last_ready {
                last_ready = ready;
                notify(Event::Changed);
            }
            thread::sleep(Duration::from_millis(10));
        }
    }

    fn queue_completion(
        &self,
        shared: &Shared,
        socket: Option<&mut UnixStream>,
        sender: &EventLoopSender,
        request: &CompletionRequest,
    ) -> io::Result<()> {
        let input = self.root.join(format!("complete-{}", request.id));
        let result = (|| {
            let mut file = OpenOptions::new()
                .write(true)
                .create_new(true)
                .mode(0o600)
                .open(&input)?;
            let characters = request.buffer[..request.caret].chars().count();
            writeln!(file, "{characters}")?;
            file.write_all(request.buffer.as_bytes())?;
            file.write_all(&[0])?;
            let state = shared.state.lock().unwrap();
            if state.prompt != Some(request.generation)
                || state.inflight.is_some()
                || !state
                    .completion
                    .as_ref()
                    .is_some_and(|pending| pending.id == request.id)
                || shared.stopped.load(Ordering::Acquire)
                || !shared.foreground()
            {
                return Err(io::Error::other(
                    "The shell is no longer ready for completion",
                ));
            }
            let socket =
                socket.ok_or_else(|| io::Error::other("Shell input channel is unavailable"))?;
            let record = format!("C {} {}\n", request.generation, request.id);
            match socket.write(record.as_bytes()) {
                Ok(size) if size == record.len() => {}
                _ => {
                    let _ = socket.shutdown(std::net::Shutdown::Both);
                    return Err(io::Error::other("Could not queue completion"));
                }
            }
            sender
                .send(Msg::Input(self.wake.as_bytes().to_vec().into()))
                .map_err(|_| io::Error::other("PTY closed during completion"))
        })();
        if result.is_err() {
            let _ = fs::remove_file(input);
        }
        result
    }

    fn queue(
        &self,
        shared: &Shared,
        socket: Option<&mut UnixStream>,
        sender: &EventLoopSender,
        request: &Request,
    ) -> io::Result<PathBuf> {
        if !shared.foreground() {
            return Err(io::Error::other(
                "The shell is no longer at its confirmed prompt",
            ));
        }
        let socket =
            socket.ok_or_else(|| io::Error::other("Shell input channel is unavailable"))?;
        let path = self.root.join(format!("draft-{}", request.generation));
        let result = (|| {
            let mut file = OpenOptions::new()
                .write(true)
                .create_new(true)
                .mode(0o600)
                .open(&path)?;
            file.write_all(request.draft.as_bytes())?;
            file.write_all(&[0])?;
            let record = format!("S {}\n", request.generation);
            // Serialize the final dispatch with user input invalidation. Both
            // socket writes and the event-loop send are nonblocking here.
            let state = shared.state.lock().unwrap();
            if state.inflight != Some(request.generation)
                || state.cancelled
                || shared.stopped.load(Ordering::Acquire)
                || !shared.foreground()
            {
                return Err(io::Error::other(
                    "Command submission was cancelled before dispatch",
                ));
            }
            // A partial control record closes the channel before any wake key.
            match socket.write(record.as_bytes()) {
                Ok(length) if length == record.len() => {}
                _ => {
                    let _ = socket.shutdown(std::net::Shutdown::Both);
                    return Err(io::Error::other("Could not queue shell submission"));
                }
            }
            sender
                .send(Msg::Input(self.wake.as_bytes().to_vec().into()))
                .map_err(|_| io::Error::other("PTY closed while submitting the command"))?;
            Ok(())
        })();
        if result.is_err() {
            let _ = fs::remove_file(&path);
        }
        result.map(|()| path)
    }
}

impl Drop for Prepared {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.root);
    }
}

#[derive(Default)]
struct State {
    prompt: Option<u64>,
    inflight: Option<u64>,
    cancelled: bool,
    completion: Option<CompletionRequest>,
    completion_deadline: Option<Instant>,
}
impl State {
    fn expired_completion(&mut self, now: Instant) -> Option<CompletionRequest> {
        if self
            .completion_deadline
            .is_some_and(|deadline| now >= deadline)
        {
            self.completion_deadline = None;
            self.completion.take()
        } else {
            None
        }
    }
}
struct Shared {
    master: File,
    pid: i32,
    state: Mutex<State>,
    stopped: AtomicBool,
}
impl Shared {
    fn foreground(&self) -> bool {
        // SAFETY: the descriptor is owned for the lifetime of this shared state.
        unsafe { libc::tcgetpgrp(self.master.as_raw_fd()) == self.pid }
    }
    fn prompt(&self) -> Option<u64> {
        if self.stopped.load(Ordering::Acquire) || !self.foreground() {
            return None;
        }
        let state = self.state.lock().unwrap();
        if state.inflight.is_some() {
            None
        } else {
            state.prompt
        }
    }
}
enum Work {
    Submit(Request),
    Complete(CompletionRequest),
}
struct Request {
    generation: u64,
    draft: String,
}
#[derive(Clone)]
pub(super) struct Handle {
    shared: Arc<Shared>,
    requests: mpsc::Sender<Work>,
}
impl Handle {
    pub fn prompt(&self) -> Option<u64> {
        self.shared.prompt()
    }
    pub fn invalidate(&self) {
        let mut state = self.shared.state.lock().unwrap();
        state.prompt = None;
        state.cancelled = state.inflight.is_some();
    }
    pub fn stop(&self) {
        self.shared.stopped.store(true, Ordering::Release);
    }
    pub fn complete(&self, request: CompletionRequest) -> Result<(), String> {
        if !request.valid() {
            return Err("Completion requires a valid UTF-8 caret and text without NUL".into());
        }
        if self.shared.prompt() != Some(request.generation) {
            return Err("The shell is no longer ready for completion".into());
        }
        let mut state = self.shared.state.lock().unwrap();
        if state.prompt != Some(request.generation) || state.inflight.is_some() {
            return Err("The shell prompt changed before completion".into());
        }
        state.completion = Some(request.clone());
        state.completion_deadline = Some(Instant::now() + COMPLETION_TIMEOUT);
        self.requests
            .send(Work::Complete(request))
            .map_err(|_| "Shell input worker stopped".into())
    }

    pub fn submit(&self, generation: u64, draft: String) -> Result<(), String> {
        if draft.contains('\0') {
            return Err("Commands cannot contain NUL characters".into());
        }
        if !self.shared.foreground() || self.shared.stopped.load(Ordering::Acquire) {
            return Err("The shell is no longer ready for command input".into());
        }
        let mut state = self.shared.state.lock().unwrap();
        if state.prompt != Some(generation) || state.inflight.is_some() {
            return Err("The shell prompt changed before submission".into());
        }
        state.inflight = Some(generation);
        state.cancelled = false;
        state.prompt = None;
        if self
            .requests
            .send(Work::Submit(Request { generation, draft }))
            .is_err()
        {
            state.inflight = None;
            return Err("Shell input worker stopped".into());
        }
        Ok(())
    }
}

fn process_record(shared: &Shared, record: &[u8], notify: &impl Fn(Event)) -> bool {
    let Some(text) = std::str::from_utf8(record).ok() else {
        return false;
    };
    let Some((kind, value)) = text.trim().split_once(' ') else {
        return false;
    };
    let Ok(generation) = value.parse::<u64>() else {
        return false;
    };
    let mut state = shared.state.lock().unwrap();
    match kind {
        "P" => {
            if let Some(pending) = state.inflight.take() {
                notify(Event::Submitted {
                    generation: pending,
                    result: Err("The shell prompt changed before acceptance".into()),
                });
            }
            state.prompt = Some(generation);
        }
        "B" => state.prompt = None,
        "A" | "R" if state.inflight == Some(generation) => {
            state.inflight = None;
            state.prompt = None;
            notify(Event::Submitted {
                generation,
                result: if kind == "A" {
                    Ok(())
                } else {
                    Err("The shell rejected a stale command submission".into())
                },
            });
            return true;
        }
        _ => {}
    }
    false
}

fn trusted_peer(socket: &UnixStream, pid: i32) -> bool {
    let mut peer = std::mem::MaybeUninit::<libc::ucred>::uninit();
    let mut length = std::mem::size_of::<libc::ucred>() as libc::socklen_t;
    // SAFETY: getsockopt writes one ucred into the correctly sized output slot.
    let result = unsafe {
        libc::getsockopt(
            socket.as_raw_fd(),
            libc::SOL_SOCKET,
            libc::SO_PEERCRED,
            peer.as_mut_ptr().cast(),
            &mut length,
        )
    };
    if result != 0 {
        return false;
    }
    // SAFETY: a successful SO_PEERCRED call initialized the complete ucred.
    let peer = unsafe { peer.assume_init() };
    peer.pid == pid && peer.uid == unsafe { libc::getuid() }
}

fn read_candidates(
    path: &std::path::Path,
    request: &CompletionRequest,
) -> io::Result<Vec<Candidate>> {
    let file = File::open(path)?;
    let mut bytes = Vec::new();
    file.take(4 * 1024 * 1024 + 1).read_to_end(&mut bytes)?;
    if bytes.len() > 4 * 1024 * 1024 {
        return Err(io::Error::other(
            "Completion result exceeded the size limit",
        ));
    }
    decode_candidates(&bytes, request)
}

fn decode_candidates(bytes: &[u8], request: &CompletionRequest) -> io::Result<Vec<Candidate>> {
    let mut fields = bytes.split(|byte| *byte == 0);
    let mut candidates = Vec::new();
    while let Some(caret) = fields.next().filter(|field| !field.is_empty()) {
        let buffer = fields
            .next()
            .ok_or_else(|| io::Error::other("Incomplete completion result"))?;
        let mut buffer = String::from_utf8(buffer.to_vec()).map_err(io::Error::other)?;
        let character_caret = std::str::from_utf8(caret)
            .map_err(io::Error::other)?
            .parse::<usize>()
            .map_err(io::Error::other)?;
        if character_caret > buffer.chars().count() {
            return Err(io::Error::other("Invalid completion caret"));
        }
        let mut caret = buffer
            .char_indices()
            .nth(character_caret)
            .map_or(buffer.len(), |(offset, _)| offset);
        // ZLE can insert an auto-removable space before an existing space.
        // The app keeps a snapshot rather than ZLE's removable-suffix state.
        let suffix = &request.buffer[request.caret..];
        if suffix.starts_with(' ')
            && buffer.get(caret..) == Some(suffix)
            && buffer[..caret].ends_with(' ')
        {
            buffer.remove(caret - 1);
            caret -= 1;
        }
        let label = buffer.clone();
        if !candidates
            .iter()
            .any(|candidate: &Candidate| candidate.buffer == buffer && candidate.caret == caret)
        {
            candidates.push(Candidate {
                label,
                buffer,
                caret,
            });
        }
        if candidates.len() == 128 {
            break;
        }
    }
    Ok(candidates)
}

#[cfg(test)]
mod completion_tests {
    use super::*;

    #[test]
    fn missing_reply_expires_once_and_a_new_request_has_its_own_deadline() {
        let now = Instant::now();
        let request = CompletionRequest {
            id: 1,
            generation: 2,
            buffer: String::new(),
            caret: 0,
        };
        let mut state = State {
            completion: Some(request.clone()),
            completion_deadline: Some(now + COMPLETION_TIMEOUT),
            ..State::default()
        };
        assert!(state.expired_completion(now).is_none());
        assert_eq!(
            state.expired_completion(now + COMPLETION_TIMEOUT),
            Some(request.clone())
        );
        assert!(state.expired_completion(now + COMPLETION_TIMEOUT).is_none());
        state.completion = Some(CompletionRequest { id: 2, ..request });
        state.completion_deadline = Some(now + COMPLETION_TIMEOUT * 2);
        assert!(state.expired_completion(now + COMPLETION_TIMEOUT).is_none());
        assert_eq!(
            state
                .expired_completion(now + COMPLETION_TIMEOUT * 2)
                .unwrap()
                .id,
            2
        );
    }

    #[test]
    fn native_character_carets_become_utf8_offsets_and_keep_suffix() {
        let request = CompletionRequest {
            id: 1,
            generation: 2,
            buffer: "echo café al suffix".into(),
            caret: 13,
        };
        let candidates =
            decode_candidates(b"16\0echo caf\xc3\xa9 alpha  suffix\0", &request).unwrap();
        assert_eq!(candidates.len(), 1);
        assert_eq!(candidates[0].buffer, "echo café alpha suffix");
        assert_eq!(candidates[0].caret, "echo café alpha".len());
        assert!(decode_candidates(b"999\0short\0", &request).is_err());
    }
}
