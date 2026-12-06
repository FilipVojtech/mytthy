#!/usr/bin/env python3
"""Build test-only input and fault-injection helpers outside the source tree."""
import argparse
import os
from pathlib import Path
import subprocess
import tomllib

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('output',type=Path)
parser.add_argument('--protocol',type=Path,help='Override fake-input.xml from the locked plasma protocol crate')
args=parser.parse_args()
source=Path(__file__).resolve().parent
output=args.output.resolve();output.mkdir(parents=True,exist_ok=True)
protocol=args.protocol
if protocol is None:
    lock=tomllib.loads((source.parents[1]/'Cargo.lock').read_text())
    version=next(p['version'] for p in lock['package'] if p['name']=='wayland-protocols-plasma')
    cache=Path(os.environ.get('CARGO_HOME',Path.home()/'.cargo'))/'registry/src'
    candidates=list(cache.glob('*/wayland-protocols-plasma-'+version+'/plasma-wayland-protocols/src/protocols/fake-input.xml'))
    if not candidates:parser.error('Run cargo fetch --locked first, or pass --protocol /path/to/fake-input.xml')
    protocol=candidates[0]
subprocess.run(['wayland-scanner','client-header',str(protocol),str(output/'fake-input-client.h')],check=True)
subprocess.run(['wayland-scanner','private-code',str(protocol),str(output/'fake-input-protocol.c')],check=True)
subprocess.run(['gcc','-O2','-I'+str(output),'-o',str(output/'input'),str(source/'input.c'),str(output/'fake-input-protocol.c'),'-lwayland-client','-lm'],check=True)
subprocess.run(['gcc','-shared','-fPIC','-o',str(output/'shell_fixture.so'),str(source/'shell_fixture.c'),'-ldl','-pthread'],check=True)
subprocess.run(['gcc','-O2','-o',str(output/'fail_pty'),str(source/'fail_pty.c')],check=True)
print(output)
