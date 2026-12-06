"""Crea l'eseguibile con PyInstaller per il sistema operativo corrente.
Uso:  pip install -r requirements.txt pyinstaller  &&  python build.py
Output: dist/Sguardo/  (comprimilo in .zip e caricalo su itch.io)"""
import platform, subprocess, sys, shutil, os

name = 'Sguardo'
args = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--name', name,
        '--collect-all', 'moderngl', '--collect-all', 'glcontext', '--hidden-import', 'glcontext',
        '--exclude-module', 'tkinter', '--exclude-module', 'PIL', '--exclude-module', 'pkg_resources', '--exclude-module', 'setuptools', 'main.py']
if platform.system() in ('Windows', 'Darwin'):
    args.insert(4, '--windowed')
subprocess.check_call(args)
out = os.path.join('dist', name)
shutil.copy('README.md', out) if os.path.isdir(out) else None
tag = {'Windows': 'windows', 'Darwin': 'macos', 'Linux': 'linux'}[platform.system()]
shutil.make_archive(f'Sguardo-{tag}', 'zip', 'dist', name if os.path.isdir(out) else None)
print('Creato', f'Sguardo-{tag}.zip')
