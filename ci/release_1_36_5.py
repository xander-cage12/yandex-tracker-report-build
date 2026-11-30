"""Нативный выпуск 1.36.5: исправление дублей задач, 70 обязательных тестов и новая платформа Linux x64."""
import hashlib
import json
import os
import platform
import sys
import tarfile
import traceback
import release_1_36_3 as previous

legacy = previous.legacy
base = previous.base
base.SOURCE = "f6393dbcf849e684d9b6ad0cc90c31c061d04584"
base.VERSION, base.BUILD = "1.36.5", "58"
base.PACKAGE = "/packages/generic/yandex-tracker-report/" + base.VERSION + "-" + base.RUN
base.TARGETS = ("windows-x64", "linux-x64", "macos-x64", "macos-arm64")
TAG = legacy.TAG = "v" + base.VERSION
EXPECTED_TESTS = dict(run=70, failures=0, errors=0, skipped=0, expected_failures=0, unexpected_successes=0)
COMMON_SUPPORT = ["TRUST_AND_SECURITY.md", "BUILDING.md", "BINARY_SHA256SUMS"]
LINUX_SUPPORT = ["run_report.sh", "run_report_gui.sh", "README_LINUX.md"]
LINUX_EXECUTABLES = ["YandexTrackerReport", "YandexTrackerReportCLI"]


def helpers_for(target):
    if target == "windows-x64":
        return {"prepare_windows.ps1"}
    if target == "linux-x64":
        return set(LINUX_SUPPORT)
    return {"prepare_macos.command"}


def check_tests(info):
    icons = "window-icon-runtime" if info.get("target") == "linux-x64" else "verified"
    if info.get("strict_tests") != EXPECTED_TESTS or info.get("embedded_icons") != icons:
        raise base.ReleaseError("Не подтверждены все 70 тестов без пропусков или проверка иконок")


def run(args, cwd=None, extra_env=None, timeout=900, stage="command"):
    if stage == "source-tests":
        env = dict(extra_env or {})
        env.update(REQUIRE_GUI="1", YTR_TEST_RESULTS=str(previous.RESULTS))
        return previous.ORIGINAL_RUN([sys.executable, base.ROOT / "ci/strict_tests_1_36_5.py"],
                                     cwd, env, timeout=timeout, stage=stage)
    return previous.run(args, cwd, extra_env, timeout=timeout, stage=stage)


def build_linux():
    """Сборка Linux x64: PyInstaller onefile для CLI и GUI, проверки под Xvfb, TAR.GZ с правами выполнения."""
    if not sys.platform.startswith("linux") or platform.machine() not in ("x86_64", "AMD64"):
        raise base.ReleaseError("Платформа раннера не соответствует linux-x64")
    if not os.environ.get("DISPLAY"):
        raise base.ReleaseError("Для проверки GUI нужен DISPLAY (запуск через xvfb-run)")
    orig = previous.ORIGINAL_RUN
    base.CURRENT_STAGE = "generate-icons"
    previous.load_icons().write_icons(previous.ICONS)
    orig([sys.executable, "-m", "pip", "install", "-r", base.SRC / "requirements.txt", "pyinstaller==6.22.3"], stage="dependencies")
    run([sys.executable, "-m", "unittest"], base.SRC, stage="source-tests")
    output = base.PRIVATE / "frozen"
    common = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--noupx",
              "--distpath", output, "--workpath", base.PRIVATE / "work", "--specpath", base.PRIVATE,
              "--paths", base.SRC, "--runtime-hook", base.ROOT / "ci/portable_hook.py"]
    orig(common + ["--onefile", "--console", "--name", "YandexTrackerReportCLI", base.SRC / "tracker_report.py"], base.SRC, stage="package-cli")
    orig(common + ["--onefile", "--windowed", "--name", "YandexTrackerReport", base.ROOT / "ci/gui_entry.py"], base.SRC, stage="package-gui")
    stage = base.PRIVATE / "YandexTrackerReport"
    stage.mkdir()
    for name in LINUX_EXECUTABLES:
        base.shutil.copy2(output / name, stage / name)
    for name in LINUX_SUPPORT + ["TRUST_AND_SECURITY.md", "BUILDING.md", "README.md", "UPDATING.md"]:
        base.shutil.copy2(base.SRC / name, stage / name)
    for name in LINUX_EXECUTABLES + ["run_report.sh", "run_report_gui.sh"]:
        (stage / name).chmod(0o755)
    base.shutil.copy2(previous.ICONS / "app_icon.png", stage / "app_icon.png")
    base.shutil.copy2(previous.RESULTS, stage / "TEST-RESULTS.json")
    cli, gui = stage / "YandexTrackerReportCLI", stage / "YandexTrackerReport"
    if base.VERSION.encode() not in orig([cli, "--version"], stage, timeout=120, stage="smoke-cli-version"):
        raise base.ReleaseError("Проверка версии готового CLI не пройдена")
    orig([cli, "--help"], stage, timeout=120, stage="smoke-cli-help")
    if base.VERSION.encode() not in orig(["/bin/sh", stage / "run_report.sh", "--version"], stage, timeout=120, stage="smoke-run-report-sh"):
        raise base.ReleaseError("Проверка run_report.sh не пройдена")
    orig([gui], stage, {"YTR_BUILD_SMOKE_TEST": "1"}, timeout=120, stage="smoke-gui")
    orig(["/bin/sh", stage / "run_report_gui.sh"], stage, {"YTR_BUILD_SMOKE_TEST": "1"}, timeout=120, stage="smoke-run-report-gui-sh")
    for name in ("run_report.sh", "run_report_gui.sh"):
        orig(["/bin/sh", "-n", stage / name], stage, stage="helper-linux-syntax")
    glibc = orig(["ldd", "--version"], stage, stage="glibc-version").decode("utf-8", errors="replace").splitlines()[0]
    for folder in ("config", "logs"):
        base.shutil.rmtree(stage / folder, ignore_errors=True)
        (stage / folder).mkdir()
    sums = "".join(hashlib.sha256((stage / n).read_bytes()).hexdigest() + "  " + n + "\n" for n in LINUX_EXECUTABLES)
    (stage / "BINARY_SHA256SUMS").write_text(sums, encoding="ascii", newline="\n")
    (stage / "INSTALL.txt").write_text(
        "Распакуйте архив целиком в папку с правом записи: tar -xzf <архив>. Python включён.\n"
        "GUI: ./run_report_gui.sh или ./YandexTrackerReport (нужен сеанс X11/XWayland).\n"
        "CLI: ./run_report.sh --help или ./YandexTrackerReportCLI --help.\n"
        "Проверка целостности: sha256sum -c BINARY_SHA256SUMS.\n"
        "Требуется x86_64 и glibc не старше сборочной: " + glibc + ".\n"
        "Бинарники не подписаны. Реальная выгрузка из Трекера в CI не проверялась. Подробнее: README_LINUX.md.\n",
        encoding="utf-8", newline="\n")
    support = COMMON_SUPPORT + LINUX_SUPPORT
    info = {"version": base.VERSION, "build": base.BUILD, "source_sha": base.SOURCE, "target": "linux-x64",
            "workflow_sha": os.environ.get("GITHUB_SHA"), "run": base.RUN, "python": sys.version,
            "os": platform.platform(), "glibc": glibc, "release_tag": TAG,
            "dependencies": orig([sys.executable, "-m", "pip", "freeze"], stage="dependency-manifest").decode("utf-8", errors="replace"),
            "verification": "Строгие исходные тесты под Xvfb, CLI --version/--help, run_report.sh, запуск и закрытие GUI напрямую и через run_report_gui.sh",
            "signing": "Linux-бинарники не подписаны; целостность — SHA-256",
            "support_files": support, "support_verification": "sh -n для run_report.sh и run_report_gui.sh; права 0755",
            "strict_tests": json.loads(previous.RESULTS.read_text(encoding="utf-8")),
            "embedded_icons": "window-icon-runtime"}
    (stage / "BUILD-INFO.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    base.CURRENT_STAGE = "archive-release"
    archive = base.PRIVATE / base.filename("linux-x64")
    with tarfile.open(archive, "w:gz") as stream:
        stream.add(stage, arcname=stage.name)
    with tarfile.open(archive, "r:gz") as stream:
        members = {m.name: m for m in stream.getmembers()}
        required = [stage.name + "/" + n for n in support + ["BUILD-INFO.json", "TEST-RESULTS.json"] + LINUX_EXECUTABLES]
        if any(n not in members for n in required):
            raise base.ReleaseError("В TAR.GZ отсутствуют обязательные файлы Linux")
        if any(not members[stage.name + "/" + n].mode & 0o111 for n in LINUX_EXECUTABLES + ["run_report.sh", "run_report_gui.sh"]):
            raise base.ReleaseError("В TAR.GZ потеряны права выполнения")
    check_tests(info)
    info.update({"file": archive.name, "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(), "size": archive.stat().st_size})
    (base.PRIVATE / "linux-x64.json").write_text(json.dumps(info), encoding="utf-8")
    print("Сборка Linux x64 и все проверки пройдены")


def build(target):
    if target == "linux-x64":
        build_linux()
    else:
        previous.build(target)


def publish():
    legacy.preflight()
    manifests = []
    for target in base.TARGETS:
        info = base.read_json(base.PACKAGE + "/" + target + ".json")
        check_tests(info)
        expected = (base.SOURCE, base.VERSION, base.BUILD, target, base.RUN, base.filename(target), TAG)
        actual = (info["source_sha"], info["version"], info["build"], info["target"], info["run"], info["file"], info.get("release_tag"))
        required = helpers_for(target) | {"TRUST_AND_SECURITY.md", "BUILDING.md", "BINARY_SHA256SUMS"}
        if actual != expected or not required.issubset(info.get("support_files", [])):
            raise base.ReleaseError("Несоответствие манифеста или состава файлов сопровождения: " + target)
        data = base.request(base.PACKAGE + "/" + info["file"], "GITLAB_READ_TOKEN")
        if len(data) != info["size"] or hashlib.sha256(data).hexdigest() != info["sha256"]:
            raise base.ReleaseError("Контрольная сумма загруженного архива не совпадает: " + target)
        manifests.append(info)
    sums = "".join(i["sha256"] + "  " + i["file"] + "\n" for i in manifests)
    base.upload("SHA256SUMS", sums.encode())
    base.upload("BUILD-MANIFEST.json", json.dumps(manifests, indent=2, ensure_ascii=False).encode())
    names = [i["file"] for i in manifests] + ["SHA256SUMS", "BUILD-MANIFEST.json"]
    links = [{"name": n, "url": base.API + base.PACKAGE + "/" + n, "link_type": "package"} for n in names]
    glibc = next((i.get("glibc", "") for i in manifests if i["target"] == "linux-x64"), "")
    description = (
        "## Версия 1.36.5, сборка 58\n\n"
        "### Исправлено: дубли задач в отчётах\n\n"
        "Задача, уже добавленная в отчёт как связанная, могла повторно попасть как основная. "
        "Результат зависел от порядка обработки и гонки потоков: в отчёте за 01.09–30.11.2026 было 147 строк при 130 уникальных задачах. "
        "Теперь выгрузка идёт в три этапа: повторы в результатах поиска отбрасываются по ключу, затем отбираются основные задачи, "
        "и только после этого добавляются связанные задачи, которых нет среди основных. Каждая задача — одна строка. "
        "Порядок строк — естественная сортировка по ключу, он не зависит от числа потоков.\n\n"
        "### Изменения поведения\n\n"
        "- Связанные задачи проходят те же фильтры проектов и периода, что и основные. Если выбраны проекты, связанные задачи "
        "из других проектов и без проекта больше не создают лист «Без проекта».\n"
        "- По документации API Трекера: поиск сортируется по `\"Sort by\": Created ASC`, проект проверяется по `project.primary` "
        "и `project.secondary`, журнал изменений читается по всем страницам через `Link: rel=\"next\"`.\n"
        "- Поиск прежних установок для переноса настроек пропускает недоступные для чтения соседние каталоги "
        "(раньше PermissionError мешал запуску GUI).\n"
        "- Журнал выгрузки показывает число повторов, пропущенных связанных задач и итог «основных/связанных».\n"
        "- run_report.bat и run_report_gui.bat: заголовок окна, запасной запуск через `py -3` / `pyw -3`, вывод кода ошибки.\n"
        "- Новая платформа Linux x64: GUI и CLI, run_report.sh, run_report_gui.sh, README_LINUX.md.\n\n"
        "### Проверки\n\n"
        "Исходный коммит: `" + base.SOURCE + "`; GitLab CI закреплённого коммита в main прошёл успешно. "
        "На Windows x64, Linux x64, macOS Intel и Apple Silicon выполнены все 70 тестов без ошибок и пропусков, "
        "включая 17 регрессионных тестов на дубли на обезличенных данных инцидента. "
        "Проверены готовые CLI --version/--help и запуск GUI, встроенные иконки Windows/macOS, helper Windows с -WhatIf, "
        "синтаксис helper macOS и Linux-скриптов, ad-hoc подписи macOS и SHA-256 загруженных архивов.\n\n"
        "### Состав\n\n"
        "Четыре архива, SHA256SUMS и BUILD-MANIFEST.json.\n\n"
        "### Ограничения\n\n"
        "Windows без доверенной подписи издателя; macOS — ad-hoc без Developer ID/notarization; Linux не подписан. "
        "Linux-сборка требует x86_64 и glibc не старше сборочной (" + glibc + "). "
        "Исправление проверено на модели API с реальной структурой задач и связей, без обращения к Трекеру. "
        "Формат настроек не изменился. Предыдущие релизы не изменяются."
    )
    previous.ORIGINAL_REQUEST("/releases", "GITLAB_PUBLISH_TOKEN", "POST", {
        "name": "Yandex Tracker Report 1.36.5 — сборка 58", "tag_name": TAG, "ref": base.SOURCE,
        "description": description, "assets": {"links": links}})
    print("Опубликован выпуск GitLab " + TAG + " с четырьмя архивами")


previous.check_tests = check_tests
base.run = run

if __name__ == "__main__":
    base.PRIVATE.mkdir(parents=True, exist_ok=True)
    try:
        mode = sys.argv[1] if len(sys.argv) == 2 else ""
        base.CURRENT_STAGE = mode
        target = os.environ.get("TARGET", "")
        if mode in ("build", "upload", "diagnostics") and target not in base.TARGETS:
            raise base.ReleaseError("Неверная целевая платформа")
        if mode == "preflight": legacy.preflight()
        elif mode == "fetch": base.fetch()
        elif mode == "build": build(target)
        elif mode == "upload": base.upload_build(target)
        elif mode == "diagnostics": base.diagnostics(target)
        elif mode == "release": publish()
        else: raise base.ReleaseError("Неизвестная операция")
    except Exception as error:
        with base.LOG.open("a", encoding="utf-8") as stream:
            traceback.print_exc(file=stream)
        detail = str(error) if isinstance(error, base.ReleaseError) else type(error).__name__
        print("Ошибка выпуска на этапе " + base.CURRENT_STAGE + ": " + detail +
              "; подробности в приватной диагностике GitLab.", file=sys.stderr)
        sys.exit(1)
