# Нативный выпуск 1.36.5, сборка 58

Точка входа: ci/release_1_36_5.py. Драйвер переиспользует цепочку release_1_36_3.py → release_1_36_2.py → release.py. Закреплены версия 1.36.5, сборка 58, исходный коммит 6aef364504eb3cb4285ec2930fd3abd89072d769 (main GitLab) и тег v1.36.5. Пакетный префикс: 1.36.5-<run>-<attempt>. Существующие выпуски не перезаписываются.

## Платформы

windows-x64 (windows-2025), linux-x64 (ubuntu-22.04), macos-x64 (macos-15-intel), macos-arm64 (macos-15); Python 3.12, PyInstaller 6.22.3.

Linux x64 добавлен в 1.36.5. CLI и GUI собираются в onefile. Строгие тесты и проверка GUI выполняются под xvfb-run. Проверяются CLI --version/--help, run_report.sh --version, запуск и закрытие GUI напрямую и через run_report_gui.sh, sh -n для скриптов, права 0755 в TAR.GZ. В архив входят README_LINUX.md, README.md, UPDATING.md, TRUST_AND_SECURITY.md, BUILDING.md, BINARY_SHA256SUMS, TEST-RESULTS.json, BUILD-INFO.json (с версией glibc сборки) и INSTALL.txt. Резервный каталог настроек при недоступной для записи папке программы: ${XDG_DATA_HOME:-~/.local/share}/YandexTrackerReport (ci/portable_hook.py).

## Обязательные проверки

ci/strict_tests_1_36_5.py требует ровно 69 тестов и нулевых failures, errors, skipped, expected_failures и unexpected_successes на каждой платформе. Сохранены генерация и проверка иконок Windows/macOS, helper Windows с -WhatIf, проверка синтаксиса и ad-hoc подписей macOS. Preflight ждёт до 30 минут успешного GitLab CI закреплённого SHA в main.

Publish проверяет манифесты всех четырёх платформ: результаты тестов, состав файлов сопровождения, размеры и SHA-256 загруженных архивов. Затем публикуются SHA256SUMS, BUILD-MANIFEST.json и выпуск с русским описанием. Частичный комплект не публикуется.

## Мониторинг

monitor/report_current.py добавляет версию 1.36.5 и платформу linux-x64 к поиску приватной диагностики, сохраняя прежние версии.

## Ограничения

Windows без доверенной подписи издателя; macOS — ad-hoc без Developer ID/notarization; Linux без подписи, только SHA-256. Реальные выгрузки из Трекера и полный интерактивный сценарий в CI не проверяются.
