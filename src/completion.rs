//! Completion exchanges exact editor snapshots with a shell-specific provider.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Request {
    pub id: u64,
    pub generation: u64,
    pub buffer: String,
    /// UTF-8 byte offset in `buffer`.
    pub caret: usize,
}

impl Request {
    pub fn valid(&self) -> bool {
        self.buffer.is_char_boundary(self.caret) && !self.buffer.contains('\0')
    }
}

#[derive(Clone, Debug)]
pub struct Candidate {
    pub label: String,
    pub buffer: String,
    /// UTF-8 byte offset in the completed buffer.
    pub caret: usize,
}
