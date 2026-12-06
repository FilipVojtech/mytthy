#!/usr/bin/env python3
"""Private KWin native Wayland verification support; never connects to host KWin."""
import contextlib
import json
import os
from pathlib import Path
import queue
import shutil
import signal
import subprocess
import tempfile
import threading
import time

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
from PIL import Image


def wait_for(predicate, timeout=5, message='condition'):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(.025)
    raise AssertionError('Timed out waiting for ' + message)


class Report(dbus.service.Object):
    def __init__(self, bus, reports):
        self.name = dbus.service.BusName('org.mytthy.Verification', bus)
        super().__init__(bus, '/Verification')
        self.reports = reports

    @dbus.service.method('org.mytthy.Verification', in_signature='s', out_signature='')
    def Report(self, value):
        self.reports.put(json.loads(str(value)))


class Native:
    def __init__(self, output, helpers):
        self.output = Path(output).resolve()
        self.output.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='mytthy-native-')
        self.root = Path(self.temp.name)
        self.helpers = Path(helpers).resolve()
        self.env = os.environ.copy()
        for name in ('DISPLAY', 'WAYLAND_DISPLAY', 'DBUS_SESSION_BUS_ADDRESS', 'LD_PRELOAD'):
            self.env.pop(name, None)
        self.env.update(XDG_RUNTIME_DIR=str(self.root), XDG_CONFIG_HOME=str(self.root/'config'),
                        XDG_DATA_HOME=str(self.root/'data'), XDG_CACHE_HOME=str(self.root/'cache'),
                        QT_QPA_PLATFORM='offscreen', LIBGL_ALWAYS_SOFTWARE='1',
                        KWIN_SCREENSHOT_NO_PERMISSION_CHECKS='1',
                        QT_LOGGING_RULES='kwin_scripting.debug=true')
        self.processes = []
        self.script_id = 0
        self.events = []

    def __enter__(self):
        try:
            return self._enter()
        except BaseException:
            self.__exit__(*__import__('sys').exc_info())
            raise

    def _enter(self):
        address = self.root/'address'
        self.session = subprocess.Popen(['dbus-run-session', '--', 'sh', '-c',
            'printf %s "$DBUS_SESSION_BUS_ADDRESS" > "$1"; exec sleep 7200', 'session', str(address)],
            env=self.env, stdout=subprocess.DEVNULL, stderr=(self.root/'dbus.log').open('w'))
        wait_for(lambda: address.exists() and address.read_text(), message='private session bus')
        self.env['DBUS_SESSION_BUS_ADDRESS'] = address.read_text()
        self.compositor = subprocess.Popen(['kwin_wayland', '--virtual', '--width', '1024', '--height', '768',
            '--no-lockscreen', '--no-kactivities', '--inputmethod', '/bin/true', '--socket', 'wayland-mytthy'],
            env=self.env, stdout=(self.root/'kwin.log').open('w'), stderr=subprocess.STDOUT)
        wait_for(lambda: (self.root/'wayland-mytthy').exists(), message='private Wayland socket')
        self.env['WAYLAND_DISPLAY'] = 'wayland-mytthy'
        DBusGMainLoop(set_as_default=True)
        self.bus = dbus.bus.BusConnection(self.env['DBUS_SESSION_BUS_ADDRESS'])
        wait_for(lambda: self.bus.name_has_owner('org.kde.KWin'), message='KWin bus name')
        self.reports = queue.Queue()
        self.report = Report(self.bus, self.reports)
        self.loop = GLib.MainLoop()
        self.loop_thread = threading.Thread(target=self.loop.run, daemon=True)
        self.loop_thread.start()
        self.scripting = dbus.Interface(self.bus.get_object('org.kde.KWin', '/Scripting'), 'org.kde.kwin.Scripting')
        self.shot = dbus.Interface(self.bus.get_object('org.kde.KWin', '/org/kde/KWin/ScreenShot2'), 'org.kde.KWin.ScreenShot2')
        time.sleep(.3)
        self.note('environment', os_release=Path('/etc/os-release').read_text(),
                  kwin=subprocess.check_output(['kwin_wayland','--version'],text=True).strip(),
                  backend='private KWin virtual Wayland, no --xwayland and DISPLAY unset')
        return self

    def note(self, event, **values):
        self.events.append(dict(event=event, **values))
        (self.output/'results.json').write_text(json.dumps(self.events, indent=2)+'\n')

    def script(self, code, expression='true'):
        self.script_id += 1
        p = self.root/f'script-{self.script_id}.js'
        p.write_text(code+'\ncallDBus("org.mytthy.Verification", "/Verification", "org.mytthy.Verification", "Report", JSON.stringify('+expression+'));')
        n = self.scripting.loadScript(str(p))
        if n < 0:
            raise RuntimeError('KWin rejected test script')
        dbus.Interface(self.bus.get_object('org.kde.KWin', '/Scripting/Script'+str(n)), 'org.kde.kwin.Script').run()
        result = self.reports.get(timeout=5)
        dbus.Interface(self.bus.get_object('org.kde.KWin', '/Scripting/Script'+str(n)), 'org.kde.kwin.Script').stop()
        return result

    def windows(self):
        return self.script('', 'workspace.windowList().map(w => ({id:String(w.internalId),caption:w.caption,pid:w.pid,wayland:w.waylandClient,geometry:w.frameGeometry}))')

    def resize(self, width, height):
        self.script('const w=workspace.activeWindow; w.setMaximize(false,false); w.frameGeometry={x:20,y:20,width:'+str(width)+',height:'+str(height)+'};')
        time.sleep(.3)
        return self.windows()

    def close_window(self):
        self.script('workspace.activeWindow.closeWindow();')

    def input(self, *args):
        subprocess.run([str(self.helpers/'input'), *map(str,args)], env=self.env, check=True, stdout=subprocess.DEVNULL)

    def click(self, x, y):
        self.input('move', x, y, 'wait', 60, 'button', 272, 1, 'wait', 60, 'button', 272, 0, 'wait', 60)
        time.sleep(.15)

    def descendants(self, pid):
        found=set()
        pending=[pid]
        while pending:
            parent=pending.pop()
            for task in (Path('/proc')/str(parent)/'task').glob('*'):
                try: children=[int(x) for x in (task/'children').read_text().split()]
                except FileNotFoundError: continue
                for child in children:
                    if child not in found:
                        found.add(child);pending.append(child)
        return found

    def chord(self, *keys):
        args=[]
        for key in keys: args += ['key',key,1]
        for key in reversed(keys): args += ['key',key,0]
        self.input(*args)
        time.sleep(.08)

    def type(self, text):
        letters = {c:k for c,k in zip('qwertyuiopasdfghjklzxcvbnm',[16,17,18,19,20,21,22,23,24,25,30,31,32,33,34,35,36,37,38,44,45,46,47,48,49,50])}
        plain = dict(letters, **{c:k for c,k in zip('1234567890-=[];\'`,./\\',[2,3,4,5,6,7,8,9,10,11,12,13,26,27,39,40,41,51,52,53,43])})
        plain.update({' ':57,'\n':28,'\t':15})
        shifted = dict(zip('!@#$%^&*()_+{}:"~<>?|','1234567890-=[];\'`,./\\'))
        args=[]
        for c in text:
            shift = c.isupper() or c in shifted
            base = shifted.get(c,c.lower())
            if base not in plain: raise ValueError('Use clipboard for non-US-key text: '+repr(c))
            if shift: args += ['key',42,1]
            args += ['key',plain[base],1,'key',plain[base],0]
            if shift: args += ['key',42,0]
            args += ['wait',2]
        self.input(*args)
        time.sleep(.08)

    def paste(self, text):
        p = subprocess.Popen(['wl-copy','--foreground'],stdin=subprocess.PIPE,env=self.env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        p.stdin.write(text.encode());p.stdin.close();self.processes.append(p)
        time.sleep(.1);self.chord(29,42,47)

    def command(self, text):
        self.type(text)
        self.chord(28)
        time.sleep(.15)

    def screenshot(self, name):
        path = self.output/(name+'.png')
        raw = self.root/'capture.raw'
        with raw.open('w+b') as f:
            meta = self.shot.CaptureWorkspace({},dbus.types.UnixFd(f.fileno()))
            expected=int(meta['stride'])*int(meta['height'])
            wait_for(lambda: raw.stat().st_size>=expected,message='screenshot pixels')
            f.seek(0);data=f.read()
        fmt=int(meta['format'])
        mode = {4:'BGRX',5:'BGRA',6:'BGRA',16:'RGBX',17:'RGBA',18:'RGBA'}.get(fmt)
        if mode is None: raise ValueError('Unhandled QImage format '+str(fmt))
        im=Image.frombytes('RGB' if mode.endswith('X') else 'RGBA',(int(meta['width']),int(meta['height'])),data,'raw',mode,int(meta['stride']))
        im.save(path)
        return path

    def launch(self, binary, name, shell='/usr/bin/zsh', startup='', extra=None, wrapper=None, fixture=True, wayland_debug=True):
        appdir=self.root/name;appdir.mkdir()
        zsh=appdir/'zsh';zsh.mkdir()
        (zsh/'.zshrc').write_text('PROMPT="TEST> "\nprint -r -- $$ >> '+str(appdir/'shell-pids')+'\n'+startup+'\n'
            + 'autoload -Uz add-zle-hook-widget\n_mytthy_test_ready() { print -r -- $$ >> "$MYTTHY_CASE_DIR/ready-pids"; }\n'
            + 'add-zle-hook-widget line-init _mytthy_test_ready\n')
        env=self.env | {'LD_PRELOAD':str(self.helpers/'shell_fixture.so'),
              'MYTTHY_TEST_SHELL':str(shell),'ZDOTDIR':str(zsh),'HISTFILE':str(appdir/'history'),
              'XDG_CONFIG_HOME':str(appdir/'config'),'MYTTHY_CASE_DIR':str(appdir),'WAYLAND_DEBUG':'1'}
        if not fixture:
            env.pop('LD_PRELOAD', None)
            env.pop('MYTTHY_TEST_SHELL', None)
        if not wayland_debug:
            env.pop('WAYLAND_DEBUG', None)
        if extra: env.update(extra)
        p=subprocess.Popen((wrapper or [])+[str(binary)],env=env,cwd=appdir,
            stdout=(appdir/'stdout').open('w'),stderr=(appdir/'app.log').open('w'))
        self.processes.append(p)
        wait_for(lambda:self.windows(),message='app window for '+name)
        time.sleep(.3)
        return p,appdir

    def __exit__(self, *exc):
        # Preserve evidence before deleting isolated startup/history directories.
        for appdir in self.root.iterdir():
            log=appdir/'app.log'
            if appdir.is_dir() and log.exists():
                lines=log.read_text(errors='replace').splitlines()
                useful=[line for line in lines if line.startswith(('Could ', 'MYTTHY_TEST_'))
                        or 'wl_registry' in line and ('wl_compositor' in line or 'xdg_wm_base' in line)]
                (self.output/(appdir.name+'.log')).write_text('\n'.join(useful)+'\n')
        if exc and exc[0]:
            self.note('harness-failure',error=str(exc[1]))
        child_fds=[]
        for p in self.processes:
            if p.poll() is None:
                for pid in self.descendants(p.pid):
                    with contextlib.suppress(ProcessLookupError):
                        child_fds.append(os.pidfd_open(pid))
        for p in reversed(self.processes):
            self._stop(p)
        # Failure cleanup must not strand a fixture shell/job ignoring SIGHUP.
        # pidfds ensure a reused PID is never signalled.
        for fd in child_fds:
            with contextlib.suppress(ProcessLookupError):
                signal.pidfd_send_signal(fd, signal.SIGKILL)
            os.close(fd)
        with contextlib.suppress(Exception):self.loop.quit()
        with contextlib.suppress(Exception):self.bus.close()
        for name in ('compositor','session'):
            if hasattr(self,name):self._stop(getattr(self,name))
        for name in ('kwin.log',):
            if (self.root/name).exists():shutil.copyfile(self.root/name,self.output/name)
        self.temp.cleanup()

    @staticmethod
    def _stop(p):
        if p.poll() is None:
            p.terminate()
            try:p.wait(timeout=3)
            except subprocess.TimeoutExpired:p.kill();p.wait(timeout=3)
