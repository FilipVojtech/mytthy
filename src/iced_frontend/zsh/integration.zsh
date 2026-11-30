# This channel belongs to this shell session. Terminal output cannot publish readiness.
zmodload zsh/net/socket || return 0
zsocket "$MYTTHY_INPUT_SOCKET" || return 0
typeset -gi _mytthy_fd=$REPLY _mytthy_generation=0 _mytthy_idle=0
typeset -g _mytthy_wake=$MYTTHY_INPUT_WAKE
unset MYTTHY_INPUT_SOCKET MYTTHY_INPUT_WAKE MYTTHY_USER_ZDOTDIR

_mytthy_busy() {
  emulate -L zsh
  _mytthy_idle=0
  print -r -u $_mytthy_fd -- "B $_mytthy_generation" 2>/dev/null || :
  return 0
}
_mytthy_prompt() {
  emulate -L zsh
  if [[ $CONTEXT == start && -z $BUFFER ]]; then
    (( ++_mytthy_generation ))
    _mytthy_idle=1
    print -r -u $_mytthy_fd -- "P $_mytthy_generation" 2>/dev/null || :
  else
    _mytthy_busy
  fi
  return 0
}
_mytthy_reject() {
  emulate -L zsh
  print -r -u $_mytthy_fd -- "R ${1:-0}" 2>/dev/null || :
  if [[ $_mytthy_idle == 1 && $CONTEXT == start && -z $BUFFER ]]; then
    print -r -u $_mytthy_fd -- "P $_mytthy_generation" 2>/dev/null || :
  fi
}
_mytthy_accept() {
  emulate -L zsh
  local kind generation completion_id draft_path draft
  # A private wake key without an accompanying request must leave ZLE alone.
  if ! IFS=' ' read -r -t 0.1 -u $_mytthy_fd kind generation completion_id; then
    return 0
  fi
  if [[ $kind == C ]]; then
    _mytthy_complete "$generation" "$completion_id"
    return 0
  fi
  draft_path=$_mytthy_shim/draft-$generation
  if [[ $kind != S || $generation != <-> || $generation != $_mytthy_generation ||
        $_mytthy_idle != 1 || $CONTEXT != start || -n $BUFFER || ! -f $draft_path ]]; then
    _mytthy_reject "$generation"
    return 0
  fi
  # NUL delimiters preserve embedded and trailing newlines in the UTF-8 draft.
  if ! IFS= read -r -d '' draft < "$draft_path"; then
    _mytthy_reject "$generation"
    return 0
  fi
  BUFFER=$draft
  CURSOR=${#BUFFER}
  _mytthy_idle=0
  print -r -u $_mytthy_fd -- "A $generation" 2>/dev/null || :
  zle .accept-line
}
autoload -Uz add-zle-hook-widget add-zsh-hook
add-zle-hook-widget line-init _mytthy_prompt
add-zle-hook-widget line-finish _mytthy_busy
add-zsh-hook preexec _mytthy_busy
zle -N _mytthy_accept
bindkey "$_mytthy_wake" _mytthy_accept

# Zsh completion definitions are executable shell functions. Keep their native
# matcher, quoting, ignored prefixes and option suffixes by asking ZLE to insert
# each cached match. The application receives complete replacement snapshots.
_mytthy_completion_widget() {
  if (( _mytthy_match_index == 1 )); then
    compstate[old_list]=''
    _main_complete
    _mytthy_match_count=$compstate[nmatches]
  else
    compstate[old_list]=keep
  fi
  # Native menu selection reads terminal keys and would block the control reply.
  # Candidate navigation belongs to the app, while Zsh supplies inserted text.
  unset MENUSELECT MENUMODE
  compstate[insert]="menu:$_mytthy_match_index"
  compstate[list]=''
}
zle -C _mytthy_completion_widget .complete-word _mytthy_completion_widget

_mytthy_complete() {
  emulate -L zsh
  setopt localoptions completeinword
  local generation=$1 completion_id=$2 draft caret_position
  local MENUSELECT MENUMODE
  local input_file=$_mytthy_shim/complete-$completion_id
  local output_file=$_mytthy_shim/candidates-$completion_id
  if [[ $generation != <-> || $completion_id != <-> ||
        $generation != $_mytthy_generation || $_mytthy_idle != 1 ||
        $CONTEXT != start || -n $BUFFER ]]; then
    print -r -u $_mytthy_fd -- "E $completion_id" 2>/dev/null || :
    return 0
  fi
  if ! { IFS= read -r caret_position && IFS= read -r -d '' draft; } < "$input_file"; then
    print -r -u $_mytthy_fd -- "E $completion_id" 2>/dev/null || :
    return 0
  fi
  if [[ $caret_position != <-> ]] || (( caret_position > ${#draft} )); then
    print -r -u $_mytthy_fd -- "E $completion_id" 2>/dev/null || :
    return 0
  fi
  # Completion can evaluate shell substitutions. These contexts receive no
  # suggestions until a provider can inspect them without evaluating the draft.
  if [[ $draft == *'`'* || $draft == *'$('* || $draft == *'<('* || $draft == *'>('* ]]; then
    : > "$output_file"
    print -r -u $_mytthy_fd -- "C $completion_id" 2>/dev/null || :
    return 0
  fi
  if (( ! ${+_comps} )); then
    autoload -Uz compinit
    compinit -D -i
  fi
  local _mytthy_match_index=1 _mytthy_match_count=0 index total
  local saved_buffer=$BUFFER saved_cursor=$CURSOR
  BUFFER=$draft
  CURSOR=$caret_position
  zle _mytthy_completion_widget
  total=$_mytthy_match_count
  {
    for (( index=1; index<=total && index<=128; ++index )); do
      print -rn -- "$CURSOR"$'\0'"$BUFFER"$'\0'
      (( ++_mytthy_match_index ))
      BUFFER=$draft
      CURSOR=$caret_position
      zle _mytthy_completion_widget
    done
  } > "$output_file"
  BUFFER=$saved_buffer
  CURSOR=$saved_cursor
  print -r -u $_mytthy_fd -- "C $completion_id" 2>/dev/null || :
}
