use iced::{
    Element, Font, Length,
    keyboard::{Key, key::Named},
    widget::{button, column, scrollable, text, text_editor},
};
use mytthy::{
    command_input::CommandDraft,
    completion::{Candidate, Request},
};

#[derive(Clone, Debug)]
pub(super) enum Message {
    Action(text_editor::Action),
    Submit,
    Interrupt,
    Complete,
    CompletionNext(bool),
    CompletionAccept,
    CompletionDismiss,
    CompletionChoose(usize),
}

pub(super) struct Suggestions {
    request: Request,
    pub candidates: Vec<Candidate>,
    pub selected: usize,
}

#[derive(Default)]
pub(super) struct Editor {
    pub draft: CommandDraft,
    pub content: text_editor::Content,
    pub error: Option<String>,
    pub completion: Option<Suggestions>,
    pub completion_request: Option<Request>,
    next_completion: u64,
}

impl Editor {
    pub fn perform(&mut self, action: text_editor::Action) {
        if self.draft.pending() {
            return;
        }
        self.dismiss_completion();
        self.content.perform(action);
        self.draft.replace(self.content.text());
        self.error = None;
    }

    pub fn clear(&mut self) {
        self.dismiss_completion();
        self.draft.clear();
        self.content = text_editor::Content::with_text(self.draft.text());
        self.error = None;
    }

    pub fn caret(&self) -> usize {
        let position = self.content.cursor().position;
        self.draft
            .text()
            .split_inclusive('\n')
            .take(position.line)
            .map(str::len)
            .sum::<usize>()
            + position.column
    }

    pub fn request_completion(&mut self, generation: u64) -> Request {
        self.dismiss_completion();
        self.error = None;
        self.next_completion += 1;
        let request = Request {
            id: self.next_completion,
            generation,
            buffer: self.draft.text().to_owned(),
            caret: self.caret(),
        };
        self.completion_request = Some(request.clone());
        request
    }

    pub fn receive_completion(&mut self, request: Request, result: Result<Vec<Candidate>, String>) {
        if self.completion_request.as_ref() != Some(&request)
            || self.draft.text() != request.buffer
            || self.caret() != request.caret
        {
            return;
        }
        self.completion_request = None;
        match result {
            Ok(candidates) if candidates.is_empty() => {
                self.error = Some("No completions found.".into())
            }
            Ok(candidates) => {
                self.completion = Some(Suggestions {
                    request,
                    candidates,
                    selected: 0,
                })
            }
            Err(error) => self.error = Some(error),
        }
    }

    pub fn dismiss_completion(&mut self) {
        self.completion = None;
        self.completion_request = None;
    }

    pub fn navigate_completion(&mut self, backwards: bool) {
        if let Some(menu) = &mut self.completion {
            menu.selected = if backwards {
                (menu.selected + menu.candidates.len() - 1) % menu.candidates.len()
            } else {
                (menu.selected + 1) % menu.candidates.len()
            };
        }
    }

    pub fn accept_completion(&mut self, generation: u64, chosen: Option<usize>) {
        let Some(menu) = self.completion.take() else {
            return;
        };
        if menu.request.generation != generation
            || self.draft.text() != menu.request.buffer
            || self.caret() != menu.request.caret
        {
            return;
        }
        let Some(candidate) = menu.candidates.get(chosen.unwrap_or(menu.selected)) else {
            return;
        };
        if candidate.caret > candidate.buffer.len()
            || !candidate.buffer.is_char_boundary(candidate.caret)
        {
            return;
        }
        self.draft.replace(candidate.buffer.clone());
        self.content = text_editor::Content::with_text(&candidate.buffer);
        let prefix = &candidate.buffer[..candidate.caret];
        let line = prefix.bytes().filter(|byte| *byte == b'\n').count();
        let column = prefix.rsplit('\n').next().unwrap_or("").len();
        self.content.move_to(iced::advanced::text::editor::Cursor {
            position: iced::advanced::text::editor::Position { line, column },
            selection: None,
        });
        self.error = None;
    }

    pub fn acknowledge(&mut self, generation: u64, result: Result<(), String>) {
        self.dismiss_completion();
        if self.draft.acknowledge(generation, result.is_ok()) {
            if result.is_ok() {
                self.content = text_editor::Content::new();
            }
            self.error = result.err();
        }
    }
}

pub(super) fn view<'a>(
    editor: &'a Editor,
    font_size: f32,
    terminal_selection: bool,
    ready: impl Fn() -> bool + 'a,
) -> Element<'a, Message> {
    let pending = editor.draft.pending();
    let ready_now = ready();
    let menu_open = editor.completion.is_some();
    let mut input = text_editor(&editor.content)
        .id("command-editor")
        .font(Font::MONOSPACE)
        .size(font_size)
        .wrapping(iced::widget::text::Wrapping::Glyph)
        .padding(8)
        .height(Length::Fixed((font_size * 5.0).clamp(100.0, 220.0)))
        .key_binding(move |mut press| {
            if pending || !ready() {
                return None;
            }
            let modifiers = press.modifiers;
            if modifiers.control() {
                if press.key.as_ref() == Key::Named(Named::Tab) {
                    return None;
                }
                if let Key::Character(key) = press.key.as_ref() {
                    if key.eq_ignore_ascii_case("c") && !modifiers.shift() {
                        return Some(text_editor::Binding::Custom(Message::Interrupt));
                    }
                    if modifiers.shift()
                        && (key.eq_ignore_ascii_case("t") || key.eq_ignore_ascii_case("w"))
                    {
                        return None;
                    }
                    if terminal_selection && modifiers.shift() && key.eq_ignore_ascii_case("c") {
                        return None;
                    }
                }
            }
            if editor.completion_request.is_some() && press.key.as_ref() == Key::Named(Named::Enter)
            {
                return Some(text_editor::Binding::Custom(Message::CompletionAccept));
            }
            if menu_open && !modifiers.control() && !modifiers.alt() {
                let binding = match press.key.as_ref() {
                    Key::Named(Named::ArrowUp) => Some(Message::CompletionNext(true)),
                    Key::Named(Named::ArrowDown) => Some(Message::CompletionNext(false)),
                    Key::Named(Named::Enter) => Some(Message::CompletionAccept),
                    Key::Named(Named::Escape) => Some(Message::CompletionDismiss),
                    _ => None,
                };
                if let Some(message) = binding {
                    return Some(text_editor::Binding::Custom(message));
                }
            }
            if press.key.as_ref() == Key::Named(Named::Tab)
                && !modifiers.control()
                && !modifiers.alt()
            {
                return Some(text_editor::Binding::Custom(if menu_open {
                    Message::CompletionNext(modifiers.shift())
                } else {
                    Message::Complete
                }));
            }
            if editor.completion_request.is_some()
                && press.key.as_ref() == Key::Named(Named::Escape)
            {
                return Some(text_editor::Binding::Custom(Message::CompletionDismiss));
            }
            if press.key.as_ref() == Key::Named(Named::Enter) && !modifiers.shift() {
                return Some(text_editor::Binding::Custom(Message::Submit));
            }
            // The app owns prompt input even after selecting transcript text.
            // Mouse actions still control the native editor's caret/selection.
            press.status = text_editor::Status::Focused { is_hovered: false };
            text_editor::Binding::from_key_press(press)
        });
    if !pending && ready_now {
        input = input.on_action(Message::Action);
    }
    let mut panel = column![input];
    if ready_now && let Some(menu) = &editor.completion {
        let entries = menu
            .candidates
            .iter()
            .enumerate()
            .skip(menu.selected.saturating_sub(3))
            .take(7)
            .map(|(index, candidate)| {
                button(text(&candidate.label))
                    .width(Length::Fill)
                    .on_press(Message::CompletionChoose(index))
                    .style(if index == menu.selected {
                        button::primary
                    } else {
                        button::secondary
                    })
                    .into()
            });
        panel = panel.push(
            scrollable(column(entries).spacing(2).width(Length::Fill))
                .width(Length::Fill)
                .height(Length::Fixed(140.0)),
        );
    }
    if editor.completion_request.is_some() && ready_now {
        panel = panel.push(text("Finding completions…"));
    }
    if pending {
        panel = panel.push(text("Submitting…"));
    } else if !ready_now {
        panel = panel.push(text("Draft retained until the shell prompt is ready."));
    }
    if let Some(error) = &editor.error {
        panel = panel.push(text(error));
    }
    panel.into()
}

#[cfg(test)]
mod tests {
    use super::*;
    use iced::advanced::text::editor::{Cursor, Position};

    fn editor_at(text: &str, column: usize) -> Editor {
        let mut editor = Editor::default();
        editor.draft.replace(text.into());
        editor.content = text_editor::Content::with_text(text);
        editor.content.move_to(Cursor {
            position: Position { line: 0, column },
            selection: None,
        });
        editor
    }

    #[test]
    fn stale_caret_result_is_ignored_and_acceptance_preserves_unicode_suffix() {
        let prefix = "echo café --ver";
        let mut editor = editor_at("echo café --ver tail", prefix.len());
        let request = editor.request_completion(2);
        let candidate = Candidate {
            label: "--version".into(),
            buffer: "echo café --version tail".into(),
            caret: "echo café --version".len(),
        };
        editor.content.move_to(Cursor {
            position: Position { line: 0, column: 0 },
            selection: None,
        });
        editor.receive_completion(request.clone(), Ok(vec![candidate.clone()]));
        assert!(editor.completion.is_none());
        editor.content.move_to(Cursor {
            position: Position {
                line: 0,
                column: prefix.len(),
            },
            selection: None,
        });
        editor.receive_completion(request, Ok(vec![candidate]));
        editor.accept_completion(2, None);
        assert_eq!(editor.draft.text(), "echo café --version tail");
        assert_eq!(editor.caret(), "echo café --version".len());
        assert!(!editor.draft.pending());
    }

    #[test]
    fn changed_prompt_and_dismissed_requests_cannot_replace_the_draft() {
        let mut editor = editor_at("gi", 2);
        let request = editor.request_completion(3);
        let candidate = Candidate {
            label: "git".into(),
            buffer: "git ".into(),
            caret: 4,
        };
        editor.receive_completion(request.clone(), Ok(vec![candidate.clone()]));
        editor.accept_completion(4, None);
        assert_eq!(editor.draft.text(), "gi");
        editor.request_completion(3);
        editor.dismiss_completion();
        editor.receive_completion(request, Ok(vec![candidate]));
        assert!(editor.completion.is_none());
    }
}
