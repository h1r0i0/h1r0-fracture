# Блокеры P0
1. Подписанный Microsoft vs_BuildTools.exe вернул 1602. Причина отмены не подтверждена. Сессия без прав администратора. При доступе к ПК запустить из корня в PowerShell:
```powershell
& ./.local/vs_BuildTools.exe --installPath D:\VS2022BuildTools --add Microsoft.VisualStudio.Workload.VCTools --add Microsoft.VisualStudio.Component.VC.Tools.x86.x64 --add Microsoft.VisualStudio.Component.Windows11SDK.26100 --norestart --wait
```
2. Epic Launcher открыт, интерфейс библиотеки не читается через захват окна. После проверки доступа установить UE 5.7.x через Unreal Engine → Библиотека → + → 5.7, путь Z:\Epic Games\UE_5.7. Не выбирать Preview.
3. Повторить замер памяти перед компиляцией. После закрытия окон свободно около 2.1 ГиБ. Не завершать пользовательские процессы принудительно.
