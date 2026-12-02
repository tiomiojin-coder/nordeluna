"""Install the local Online menu artwork with a source backup."""
from datetime import datetime, timezone
import hashlib
import shutil
import subprocess
import sys
import zipfile

import updater_core


def main():
    game = updater_core.DEFAULT_GAME.resolve()
    source = updater_core.ROOT / 'game-plugins/Nordeluna Online'
    target = game / 'Plugins/Nordeluna Online'
    running = subprocess.run(['powershell', '-NoProfile', '-Command',
        "@(Get-Process Game,RPGXP -ErrorAction SilentlyContinue).Count"],
        capture_output=True, text=True, check=True)
    if int(running.stdout.strip()):
        raise RuntimeError('Close the game and RPG Maker XP before installation.')
    files = [source / name for name in
             ('001_Config.rb', '015_ChatPanel.rb', '022_OnlineHub.rb', '026_Matchmaking.rb', '027_ShopPreviewAndBadges.rb', '033_HomeCards.rb', 'meta.txt')]
    files += sorted((source / 'assets').glob('home-*'))
    files += [source / 'assets/luna-coin.png']
    backup = game / 'Plugins/.backups' / ('online-menu-art-' + datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
    backup.mkdir(parents=True)
    for path in files:
        relative = path.relative_to(source)
        destination = target / relative
        if destination.exists():
            previous = backup / relative
            previous.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(destination, previous)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)
        assert hashlib.sha256(path.read_bytes()).digest() == hashlib.sha256(destination.read_bytes()).digest()
    subprocess.run([sys.executable, str(updater_core.ROOT / 'scripts/compile-online-plugin.py'), '--install'], check=True)
    version = (source / 'meta.txt').read_text(encoding='utf-8').split('Version    = ')[1].splitlines()[0]
    archive_path = updater_core.ROOT / f'build/online-update/Nordeluna-Online-{version}-Windows-patch.zip'
    with zipfile.ZipFile(archive_path) as archive:
        for path in files:
            name = 'Plugins/Nordeluna Online/' + path.relative_to(source).as_posix()
            assert archive.read(name) == path.read_bytes(), name
    print('PASS: installed source and all menu artwork match the compiled update package.')
    print('Source backup:', backup)


if __name__ == '__main__':
    main()
