using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("Password Generator")]
[assembly: AssemblyProduct("Password Generator")]

internal static class WindowsLauncher
{
    [STAThread]
    private static int Main()
    {
        string folder = AppDomain.CurrentDomain.BaseDirectory;
        string runtime = Path.Combine(folder, "_internal");
        string python = Path.Combine(runtime, "pythonw.exe");
        string script = Path.Combine(runtime, "app", "Password Generator.py");

        if (!File.Exists(python) || !File.Exists(script))
        {
            MessageBox.Show("Extract the full ZIP and keep _internal beside the executable.",
                "Password Generator", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }

        try
        {
            var start = new ProcessStartInfo(python, "-B \"" + script + "\"");
            start.WorkingDirectory = folder;
            start.UseShellExecute = false;
            using (Process app = Process.Start(start))
            {
                app.WaitForExit();
                return app.ExitCode;
            }
        }
        catch (System.ComponentModel.Win32Exception)
        {
            MessageBox.Show("The app could not start. Extract a fresh copy of the ZIP.",
                "Password Generator", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
