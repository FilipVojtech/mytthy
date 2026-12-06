#!/usr/bin/env python3
import argparse
import hashlib
import os
import shutil
from pathlib import Path
import subprocess
import time
from native_harness import Native, wait_for


def ready(d,count=1):
    wait_for(lambda:(d/'ready-pids').exists() and len(set((d/'ready-pids').read_text().split()))>=count,timeout=10,message='ZLE readiness')
    time.sleep(.15)


def draft(n):
    n.chord(29,30);n.chord(29,46)
    return subprocess.check_output(['wl-paste','--no-newline'],env=n.env,text=True,timeout=3)


def clear(n,text=''):
    n.chord(29,30);n.chord(14)
    if text:
        if text.isascii() and '\n' not in text:n.type(text)
        else:n.paste(text)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('binary');parser.add_argument('output');parser.add_argument('--helpers',required=True);parser.add_argument('--wrapper');parser.add_argument('--installroot');parser.add_argument('--omz-source',type=Path,default=Path.home()/'.oh-my-zsh');parser.add_argument('--recovery-only',action='store_true');parser.add_argument('--after-empty',action='store_true');args=parser.parse_args()
    wrapper=[args.wrapper,args.installroot] if args.wrapper else None
    with Native(args.output,args.helpers) as n:
        home=n.root/'home';home.mkdir()
        omz_copy=n.root/'omz'
        shutil.copytree(args.omz_source,omz_copy,ignore=shutil.ignore_patterns('.git','cache','custom'))
        artifact=Path(args.installroot)/args.binary.lstrip('/') if args.installroot else Path(args.binary)
        n.note('candidate',binary=args.binary,sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),installed=bool(wrapper))
        omz='''
export ZSH=/tmp/mytthy-omz-fixture
ZSH_THEME=robbyrussell
plugins=(git)
DISABLE_AUTO_UPDATE=true
zstyle ':omz:update' mode disabled
ZSH_COMPDUMP="$MYTTHY_CASE_DIR/.zcompdump"
ZSH_CACHE_DIR="$MYTTHY_CASE_DIR/cache"
ZSH_CUSTOM="$MYTTHY_CASE_DIR/custom"
mkdir -p "$ZSH_CACHE_DIR" "$ZSH_CUSTOM"
source "$ZSH/oh-my-zsh.sh"
_mytthy_slow() { sleep 6; _files; }
compdef _mytthy_slow myt-slow
_mytthy_slow_builtin() { zmodload zsh/zselect; zselect -t600; _files; }
compdef _mytthy_slow_builtin myt-builtin
'''
        omz=omz.replace('/tmp/mytthy-omz-fixture',str(omz_copy))
        p,d=n.launch(args.binary,'configured-omz',startup=omz,extra={'HOME':str(home)},wrapper=wrapper)
        ready(d)
        (d/'space file-é.txt').write_text('fixture\n')
        if not args.recovery_only:
            for name,text,expected in [('command','mytth','mytthy'),('path','cat ./space','space\\ file-é.txt'),('option','git --ver','git --version')]:
                clear(n,text);n.chord(15);time.sleep(.6)
                n.screenshot(name+'-menu')
                if name=='command':n.chord(108);n.chord(108)
                n.chord(28)
                actual=draft(n)
                assert expected in actual,(name,actual)
                n.note(name+'-completion',result='pass',accepted_draft=actual)
            clear(n,'mytthy-no-such-command-9274');n.chord(15);time.sleep(.4);n.screenshot('no-match')
            assert draft(n)=='mytthy-no-such-command-9274'
            n.note('no-match-feedback',result='draft unchanged; screenshot review required')
        if not args.after_empty:
            for name,text in [('empty',''),('whitespace','   ')]:
                clear(n,text);before=n.screenshot(name+'-before')
                n.chord(15);time.sleep(.5);n.screenshot(name+'-menu');n.chord(1)
                if not text:
                    n.type('probe');assert draft(n)=='probe'
                else:assert draft(n)==text
                n.note(name+'-completion-dismissal',result='pass',draft_unchanged=True)
        clear(n,'myt-slow ');n.chord(15);time.sleep(.25);n.screenshot('slow-pending')
        start=time.monotonic();time.sleep(5.1);n.screenshot('timeout')
        time.sleep(1)
        assert draft(n)=='myt-slow '
        clear(n,'git --ver');n.chord(15);time.sleep(.4);n.chord(28)
        assert 'git --version' in draft(n)
        n.note('timeout-and-late-reply-retry',result='pass',observation_seconds=time.monotonic()-start)
        clear(n,'myt-builtin ');n.chord(15);time.sleep(.2);n.chord(1);n.screenshot('cancelled');time.sleep(6.1)
        assert draft(n)=='myt-builtin '
        clear(n,'git --ver');n.chord(15);time.sleep(.4);n.chord(28);assert 'git --version' in draft(n)
        n.note('cancellation-and-retry',result='pass')
        # A foreground shell read consumes real PTY input, paste and Ctrl+C.
        clear(n,'read -r value; print -r -- "$value" > "$MYTTHY_CASE_DIR/foreground"');n.chord(28);time.sleep(.3)
        n.type('typed-');n.paste('pasted');n.chord(28)
        wait_for(lambda:(d/'foreground').exists(),message='foreground read')
        assert (d/'foreground').read_text()=='typed-pasted\n'
        ready(d)
        clear(n,'sleep 30');n.chord(28);time.sleep(.25);n.chord(29,46);time.sleep(.3)
        clear(n,'print interrupted > "$MYTTHY_CASE_DIR/interrupted"');n.chord(28)
        wait_for(lambda:(d/'interrupted').exists(),message='prompt after foreground interrupt')
        n.note('foreground-typing-paste-interrupt',result='pass')
        n.screenshot('foreground-recovered')
        # Plain/multiline Unicode draft, native clipboard, caret and stable footer.
        clear(n,'echo αβ\nsecond line')
        assert draft(n)=='echo αβ\nsecond line'
        n.chord(106);n.type('X');assert draft(n)=='echo αβ\nsecond lineX'
        n.note('unicode-multiline-editor-clipboard',result='pass')
        n.close_window();assert p.wait(timeout=5)==0
        p,d=n.launch(args.binary,'minimal-zsh',extra={'HOME':str(home)},wrapper=wrapper)
        ready(d);clear(n,'git --ver');n.chord(15);time.sleep(.4);n.chord(28);assert 'git --version' in draft(n)
        n.note('minimal-zsh-completion',result='pass')
        n.close_window();assert p.wait(timeout=5)==0
        n.note('priority-usability-matrix',result='completed; visual feedback/geometry review and remaining FR checks pending')

if __name__=='__main__':main()
