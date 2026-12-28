"""백업과 복원: 저장 파일들을 날짜와 시간이 붙은 ZIP 하나로 보관하고 되돌린다."""

import os
import zipfile
from datetime import datetime
from pathlib import Path

from budget_app.validators import InputError

DATA_FILES = ("transactions.jsonl", "categories.jsonl", "budgets.jsonl", "recurring.jsonl")


def create_backup(data_dir: Path) -> Path:
    """현재 저장 파일을 backups 폴더에 백업하고, 만든 파일의 위치를 돌려준다."""
    files = [data_dir / name for name in DATA_FILES if (data_dir / name).exists()]
    if not files:
        raise InputError("백업할 데이터가 없습니다.", "add 명령으로 거래를 먼저 추가하세요.")
    folder = data_dir / "backups"
    folder.mkdir(exist_ok=True)
    stamp = f"{datetime.now():%Y%m%d-%H%M%S}"  # 예: 20261228-114500
    target = folder / f"backup-{stamp}.zip"
    number = 2
    while target.exists():  # 같은 초에 또 만들어도 이전 백업을 덮어쓰지 않는다
        target = folder / f"backup-{stamp}-{number}.zip"
        number += 1
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in files:
            archive.write(file, file.name)
    return target


def restore_backup(data_dir: Path, source: Path) -> Path | None:
    """백업 파일로 되돌린다. 되돌리기 직전 상태도 백업해 그 위치를 돌려준다."""
    try:
        with zipfile.ZipFile(source) as archive:
            names = [name for name in DATA_FILES if name in archive.namelist()]
            if not names:
                raise InputError(f"가계부 백업 파일이 아닙니다: {source}", "backup 명령으로 만든 파일을 지정하세요.")
            # 정해진 이름만 꺼내므로 ZIP에 섞인 다른 파일은 무시된다
            contents = {name: archive.read(name) for name in names}
    except FileNotFoundError:
        raise InputError(f"파일을 찾을 수 없습니다: {source}", "backups 폴더의 파일 이름을 확인하세요.") from None
    except zipfile.BadZipFile:
        raise InputError(f"손상되었거나 ZIP이 아닌 파일입니다: {source}", "다른 백업 파일을 지정하세요.") from None

    data_dir.mkdir(parents=True, exist_ok=True)
    has_data = any((data_dir / name).exists() for name in DATA_FILES)
    before = create_backup(data_dir) if has_data else None
    for name, content in contents.items():
        temp = data_dir / f"{name}.restore"
        temp.write_bytes(content)
        os.replace(temp, data_dir / name)  # 임시 파일에 쓴 뒤 한 번에 교체
    return before
