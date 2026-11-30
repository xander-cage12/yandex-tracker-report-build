"""Мониторинг текущего выпуска с сохранением поддержки предыдущих версий."""
import report

report.VERSIONS = ("1.36.5", "1.36.4", "1.36.3", "1.36.2", "1.36.1")
report.TARGETS = ("windows-x64", "linux-x64", "macos-x64", "macos-arm64")

if __name__ == "__main__":
    report.main()
