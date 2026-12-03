' launch_watchdog.vbs — hidden scheduled-task entry for the Binance data service.
Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\Users\Lenovo\trading-engines\market-data-bridge"
WshShell.Run """C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\pythonw.exe"" ""C:\Users\Lenovo\trading-engines\market-data-bridge\watchdog.py""", 0, False
Set WshShell = Nothing
