# child console: big font, fixed size, then one real run
param([string]$Cmd,[int]$Hold=3)
Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices;
public class CF { [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] public struct I { public uint cb; public uint n; public short X; public short Y; public int fam; public int w; [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string face; }
 [DllImport("kernel32.dll")] public static extern IntPtr GetStdHandle(int h);
 [DllImport("kernel32.dll", CharSet=CharSet.Unicode)] public static extern bool SetCurrentConsoleFontEx(IntPtr h, bool m, ref I i); }
"@
$i=New-Object CF+I; $i.cb=[Runtime.InteropServices.Marshal]::SizeOf($i); $i.Y=26; $i.fam=54; $i.w=400; $i.face='Consolas'
[void][CF]::SetCurrentConsoleFontEx([CF]::GetStdHandle(-11),$false,[ref]$i)
$Host.UI.RawUI.WindowTitle='ArtemisDemo'; cmd /c "mode con cols=118 lines=34"; $env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; Clear-Host
Set-Location (Join-Path $PSScriptRoot '..\..'); Start-Sleep 3
Write-Host "PS> $Cmd" -ForegroundColor Yellow
Invoke-Expression $Cmd
Start-Sleep $Hold
