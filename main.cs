using System;
using System.Diagnostics;
using System.IO;

class Program
{
    static void Main()
    {
        string baseDir = AppDomain.CurrentDomain.BaseDirectory;
        string pythonExe = Path.Combine(baseDir, "python", "pythonw.exe");
        if (!File.Exists(pythonExe))
        {
            pythonExe = Path.Combine(baseDir, "python", "python.exe");
        }
        string scriptPath = Path.Combine(baseDir, "1.py");

        ProcessStartInfo psi = new ProcessStartInfo();
        psi.FileName = pythonExe;
        psi.Arguments = "\"" + scriptPath + "\"";
        psi.WorkingDirectory = baseDir;
        psi.UseShellExecute = false;
        psi.CreateNoWindow = true;
        psi.WindowStyle = ProcessWindowStyle.Hidden;

        Process.Start(psi);
    }
}