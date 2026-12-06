import json,subprocess,time
from pathlib import Path
from PIL import Image
from native_harness import Native,wait_for
from usability_checks import ready,draft,clear

def bounds(n,path):
 im=Image.open(path).convert('RGB');g=n.windows()[0]['geometry'];x=int(g['right'])-4
 spans=[]
 for y in range(int(g['top'])+30,int(g['bottom'])-1):
  if im.getpixel((x,y))==(43,45,49):
   if not spans or y>spans[-1][-1]+1:spans.append([y])
   else:spans[-1].append(y)
 return [(r[0],r[-1]) for r in spans if len(r)>100]

with Native('/tmp/mytthy-geometry-evidence','/tmp/mytthy-verification-helpers') as n:
 home=n.root/'home';home.mkdir()
 startup='autoload -Uz compinit; compinit -D -i; _mytthy_slow() { sleep 6; _files; }; compdef _mytthy_slow myt-slow'
 p,d=n.launch('/usr/bin/mytthy','geometry',startup=startup,extra={'HOME':str(home)},wrapper=['/home/falcon/RustroverProjects/mytthy/packaging/rpm/run-installed.sh','/tmp/mytthy-cleanroot'])
 ready(d);(d/'space-file').write_text('fixture')
 g=n.windows()[0]['geometry'];n.click(g['right']-50,g['y']+48);n.click(g['x']+100,g['y']+194);n.type('24');n.click(g['x']+50,g['y']+278)
 wait_for(lambda:(d/'config/mytthy/settings.toml').exists(),message='large font saved');n.click(g['x']+50,g['y']+65)
 n.resize(320,600)
 clear(n,'echo first\ncat ./space')
 # Preserve real editor selection through a completion request/no-match response.
 for _ in range(5):n.chord(42,105)
 n.chord(29,46);selected=subprocess.check_output(['wl-paste','--no-newline'],env=n.env,text=True)
 baseline=n.screenshot('narrow-enlarged-selection');b=bounds(n,baseline);assert b,b
 n.chord(15);time.sleep(.4);feedback=n.screenshot('narrow-enlarged-no-match');assert bounds(n,feedback)==b
 n.chord(1);n.chord(29,46);assert subprocess.check_output(['wl-paste','--no-newline'],env=n.env,text=True)==selected
 n.type('X');assert draft(n)=='echo first\ncat ./X'
 n.note('narrow-enlarged-no-match-selection-focus',result='pass',editor_pixel_spans=b,selected_text=selected,points=24,window=[320,600])
 clear(n,'echo first\nmyt-slow ');baseline=n.screenshot('narrow-slow-before');b=bounds(n,baseline)
 n.chord(15);time.sleep(.25);pending=n.screenshot('narrow-slow-pending');assert bounds(n,pending)==b
 time.sleep(5.1);error=n.screenshot('narrow-timeout-error');assert bounds(n,error)==b
 time.sleep(1);assert draft(n)=='echo first\nmyt-slow '
 n.chord(106);n.type('X');assert draft(n)=='echo first\nmyt-slow X'
 n.note('narrow-enlarged-readiness-pending-error',result='pass',editor_pixel_spans=b,draft_preserved=True)
 n.close_window();assert p.wait(timeout=5)==0
