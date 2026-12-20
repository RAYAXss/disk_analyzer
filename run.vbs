' Lance Disk Analyzer sans aucune fenetre de console visible.
Dim fso, shell, scriptDir

Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = scriptDir

' Premier lancement (ou venv manquant) : installation visible pour voir les erreurs.
If Not fso.FileExists(scriptDir & "\venv\Scripts\pythonw.exe") Then
    shell.Run """" & scriptDir & "\run.bat""", 1, True
End If

' Lancement silencieux : pythonw.exe n'ouvre pas de console, fenetre masquee (0).
shell.Run """" & scriptDir & "\venv\Scripts\pythonw.exe"" main.py", 0, False
