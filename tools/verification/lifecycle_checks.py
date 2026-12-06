#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import time
from native_harness import Native, wait_for


def alive(pid):
    p=Path('/proc')/str(pid)/'stat'
    try:return p.read_text().split(') ',1)[1][0] != 'Z'
    except FileNotFoundError:return False


def pids(d):
    f=d/'shell-pids'
    return [int(x) for x in f.read_text().split()] if f.exists() else []


def close_tab(n,p,d):
    tracked=set(pids(d))|n.descendants(p.pid)
    n.chord(29,42,17)
    assert p.wait(timeout=5)==0
    wait_for(lambda:not any(alive(pid) for pid in tracked),message='shell cleanup')
    wait_for(lambda:not n.windows(),message='window close')
    return tracked


def pending_tab_handoff(n,binary):
    startup='_mytthy_slow() { sleep 6; _files; }; autoload -Uz compinit; compinit -D -i; compdef _mytthy_slow myt-slow'
    p,d=n.launch(binary,'pending-tab-handoff',startup=startup)
    wait_for(lambda:pids(d),message='pending tab shell');time.sleep(.25)
    old_shell=pids(d)[0]
    n.type('myt-slow ');n.chord(15);time.sleep(.25)
    n.chord(29,42,20);wait_for(lambda:(d/'ready-pids').exists() and len(set((d/'ready-pids').read_text().split()))==2,message='replacement tab prompt initialized');time.sleep(.1)
    n.type('print retained > "$MYTTHY_CASE_DIR/retained"')
    g=n.windows()[0]['geometry']
    n.click(g['x']+118,g['y']+48)
    wait_for(lambda:not alive(old_shell),message='pending background tab shutdown')
    time.sleep(.3)
    n.screenshot('pending-tab-closed-new-draft')
    n.chord(28)
    wait_for(lambda:(d/'retained').exists(),message='new tab draft retained after old session stopped')
    assert (d/'retained').read_text()=='retained\n'
    n.close_window();assert p.wait(timeout=5)==0
    wait_for(lambda:not any(alive(pid) for pid in pids(d)),message='handoff shells cleaned')
    n.note('pending-tab-handoff',result='pass',new_tab_draft_and_submission_preserved=True)

def advanced(n,binary):
    shell_file=n.root/'chosen-shell';shell_file.write_text('/usr/bin/zsh')
    p,d=n.launch(binary,'failure-isolation',extra={'MYTTHY_TEST_SHELL_FILE':str(shell_file)})
    wait_for(lambda:pids(d),message='healthy first tab')
    shell=pids(d)[0]
    shell_file.write_text('/no/such/mytthy-test-shell')
    n.chord(29,42,20)
    wait_for(lambda:'Could not launch' in (d/'app.log').read_text(),message='second tab failure')
    assert alive(shell) and p.poll() is None
    n.screenshot('second-tab-launch-failure')
    n.chord(29,42,15)
    n.command('print unaffected > "$MYTTHY_CASE_DIR/unaffected"')
    wait_for(lambda:(d/'unaffected').exists(),message='healthy tab remains usable')
    n.close_window();assert p.wait(timeout=5)==0
    wait_for(lambda:not alive(shell),message='healthy tab shutdown')
    n.note('launch-failure-isolation',result='pass',other_tab_input=True)

    p,d=n.launch(binary,'font-output')
    wait_for(lambda:pids(d),message='font/output shell')
    writer=d/'writer.py'
    writer.write_text('import os,signal,time\nfrom pathlib import Path\np=Path(os.environ["MYTTHY_CASE_DIR"])/"sizes"\ndef size(*a):\n s=os.get_terminal_size();p.open("a").write(f"{s.lines} {s.columns}\\n")\nsignal.signal(signal.SIGWINCH,size);size()\nfor i in range(10000):\n print(f"line {i:05d} abcdefghijklmnopqrstuvwxyz",flush=True);time.sleep(1/240)\n')
    n.command('python3 '+str(writer))
    wait_for(lambda:(d/'sizes').exists(),message='writer dimensions')
    before=(d/'sizes').read_text().splitlines()
    g=n.windows()[0]['geometry']
    n.click(g['right']-50,g['y']+48)
    n.screenshot('font-settings-before')
    n.click(g['x']+100,g['y']+194)
    n.type('24')
    n.click(g['x']+50,g['y']+278)
    settings=d/'config/mytthy/settings.toml'
    wait_for(lambda:settings.exists() and '24' in settings.read_text(),message='font save from native settings')
    wait_for(lambda:len((d/'sizes').read_text().splitlines())>len(before),message='font-driven PTY resize')
    after=(d/'sizes').read_text().splitlines()
    assert before[0]!=after[-1]
    n.screenshot('font-settings-saved')
    n.click(g['x']+50,g['y']+65)
    n.screenshot('font-output-after')
    tracked=n.descendants(p.pid)
    n.close_window();assert p.wait(timeout=5)==0
    wait_for(lambda:not any(alive(pid) for pid in tracked),message='writer and shell cleanup')
    n.note('font-settings-during-output',result='pass',saved_points=24,pty_dimensions=after,tracked_children_cleaned=len(tracked))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('binary');parser.add_argument('output');parser.add_argument('--helpers',required=True);parser.add_argument('--advanced-only',action='store_true');parser.add_argument('--handoff-only',action='store_true');args=parser.parse_args()
    binary=Path(args.binary).resolve()
    with Native(args.output,args.helpers) as n:
        n.note('candidate',binary=str(binary),sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
        if args.handoff_only:
            pending_tab_handoff(n,binary);return
        if args.advanced_only:
            advanced(n,binary);return
        p,d=n.launch(binary,'normal',extra={'MYTTHY_TEST_LOG_THREADS':'1'})
        wait_for(lambda:pids(d),message='shell ready')
        n.command('print success > "$MYTTHY_CASE_DIR/command-result"')
        wait_for(lambda:(d/'command-result').exists(),message='command submission')
        assert (d/'command-result').read_text()=='success\n'
        log=(d/'app.log').read_text()
        worker=next(int(x) for x in re.findall(r'MYTTHY_TEST_ACCOUNT_THREAD (\d+)',log) if int(x)>0)
        assert 'wl_compositor' in log and 'xdg_wm_base' in log and 'wl_surface' in log
        n.screenshot('normal-ready')
        n.command('exit');assert p.wait(timeout=5)==0
        wait_for(lambda:not n.windows(),message='shell-exit window close')
        n.note('normal-shell-exit',result='pass',worker_fixture_attempt=worker)

        for name,shell in [('missing','/no/such/mytthy-test-shell'),('nonexec',n.root/'nonexec-shell'),('invalid',n.root/('bad-'+os.fsdecode(b'\xff')))]:
            if name=='nonexec':shell.write_text('#!/bin/sh\n');shell.chmod(0o600)
            p,d=n.launch(binary,name,shell=shell)
            wait_for(lambda:'Could not launch' in (d/'app.log').read_text(),message=name+' diagnostic')
            n.screenshot(name+'-error')
            error=next(l for l in (d/'app.log').read_text().splitlines() if l.startswith('Could not launch'))
            close_tab(n,p,d)
            n.note(name+'-shell-failure',result='pass',diagnostic=error)

        p,d=n.launch(binary,'pty-failure',wrapper=[str(n.helpers/'fail_pty')])
        wait_for(lambda:'Could not launch' in (d/'app.log').read_text(),message='PTY failure diagnostic')
        error=next(l for l in (d/'app.log').read_text().splitlines() if l.startswith('Could not launch'))
        n.screenshot('pty-error');close_tab(n,p,d)
        n.note('pty-allocation-failure',result='pass',diagnostic=error,fixture='TIOCSPTLCK ioctl returns EIO')

        p,d=n.launch(binary,'worker-failure',extra={'MYTTHY_TEST_FAIL_THREAD':str(worker)})
        wait_for(lambda:'Could not start the terminal worker' in (d/'app.log').read_text(),message='worker failure diagnostic')
        error=next(l for l in (d/'app.log').read_text().splitlines() if l.startswith('Could not start'))
        n.screenshot('worker-error');close_tab(n,p,d)
        n.note('supervisor-start-failure',result='pass',diagnostic=error,fixture='pthread_create EAGAIN for observed supervisor attempt')

        p,d=n.launch(binary,'delayed-launch',extra={'MYTTHY_TEST_LOOKUP_DELAY_MS':'1200'})
        tracked=close_tab(n,p,d)
        assert not pids(d)
        n.note('close-during-account-lookup',result='pass',shell_never_started=True)

        for name,startup,command in [
          ('foreground','','sh -c \'echo $$ > "$MYTTHY_CASE_DIR/job"; exec sleep 30\''),
          ('resistant-shell',"trap '' HUP",None),
          ('pending-submission', 'precmd() { functions[_mytthy_accept]="sleep 2; ${functions[_mytthy_accept]}"; unfunction precmd; }', 'SUBMIT'),
          ('pending-completion','_mytthy_slow() { sleep 6; _files; }; autoload -Uz compinit; compinit -D -i; compdef _mytthy_slow myt-slow', 'COMPLETE'),
        ]:
            p,d=n.launch(binary,name,startup=startup)
            wait_for(lambda:pids(d),message='fixture shell')
            time.sleep(.25)
            if command=='SUBMIT':
                n.type('print pending');n.chord(28)
            elif command=='COMPLETE':
                n.type('myt-slow ');n.chord(15);time.sleep(.25)
            elif command:
                n.command(command);wait_for(lambda:(d/'job').exists(),message='foreground job')
            n.screenshot(name+'-before-close')
            job=int((d/'job').read_text()) if (d/'job').exists() else None
            tracked=close_tab(n,p,d)
            if job:wait_for(lambda:not alive(job),message='foreground job cleanup')
            n.note(name+'-close',result='pass',shells_cleaned=len(tracked),foreground_job_cleaned=bool(job))

        p,d=n.launch(binary,'tabs')
        wait_for(lambda:len(pids(d))==1,message='first tab')
        for i in range(3):
            n.chord(29,42,20);wait_for(lambda:len(pids(d))==i+2,message='new tab')
            n.command('print '+str(i)+' > "$MYTTHY_CASE_DIR/tab-'+str(i)+'"')
            wait_for(lambda:(d/('tab-'+str(i))).exists(),message='new tab command')
        n.screenshot('four-tabs')
        # Close the first background tab using its close control, leaving active tab intact.
        g=n.windows()[0]['geometry'];n.input('move',g['x']+118,g['y']+48,'button',272,1,'button',272,0)
        wait_for(lambda:not alive(pids(d)[0]),message='background tab cleanup')
        assert p.poll() is None
        n.command('print active > "$MYTTHY_CASE_DIR/active"');wait_for(lambda:(d/'active').exists(),message='active tab still usable')
        n.chord(29,42,17);wait_for(lambda:not alive(pids(d)[-1]),message='active tab cleanup')
        assert p.poll() is None
        n.close_window();assert p.wait(timeout=5)==0
        wait_for(lambda:not any(alive(x) for x in pids(d)),message='all tabs cleaned')
        n.note('independent-tabs-and-window-close',result='pass',created=4,background_close=True,active_close=True)

        for i in range(3):
            p,d=n.launch(binary,'cycle-'+str(i));wait_for(lambda:pids(d),message='cycle shell');close_tab(n,p,d)
        n.note('repeated-open-close',result='pass',cycles=3)

        p,d=n.launch(binary,'output')
        wait_for(lambda:pids(d),message='output shell')
        writer=d/'output.py'
        writer.write_text('import os,signal,time\nfrom pathlib import Path\np=Path(os.environ["MYTTHY_CASE_DIR"])/"sizes"\ndef size(*a):\n s=os.get_terminal_size();p.open("a").write(f"{s.lines} {s.columns}\\n")\nsignal.signal(signal.SIGWINCH,size);size()\nfor i in range(10000):\n print(f"line {i:05d} abcdefghijklmnopqrstuvwxyz",flush=True);time.sleep(1/240)\n')
        n.command('python3 '+str(writer))
        wait_for(lambda:(d/'sizes').exists(),message='output started')
        for width,height in [(640,480),(320,400),(900,650)]:n.resize(width,height)
        values=(d/'sizes').read_text().splitlines()
        assert len(set(values))>=3,values
        n.screenshot('sustained-output-resized')
        # Open another tab during output, then settings; this verifies UI continues to dispatch.
        n.chord(29,42,20);wait_for(lambda:len(pids(d))==2,message='tab under output')
        n.command('print usable > "$MYTTHY_CASE_DIR/usable"');wait_for(lambda:(d/'usable').exists(),message='input under output')
        g=n.windows()[0]['geometry'];n.input('move',g['right']-50,g['y']+48,'button',272,1,'button',272,0)
        n.screenshot('settings-request-during-output')
        n.close_window();assert p.wait(timeout=5)==0
        wait_for(lambda:not any(alive(x) for x in pids(d)),message='output shells cleanup')
        n.note('sustained-output-resize-and-ui',result='pass',pty_dimensions=values,new_tab_command=True,settings_requested=True,rate_lines_per_second=240)
        advanced(n,binary)
        pending_tab_handoff(n,binary)
        n.note('matrix-complete',result='pass')

if __name__=='__main__':main()
