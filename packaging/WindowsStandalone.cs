using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("Password Generator")]
[assembly: AssemblyProduct("Password Generator")]

internal static class WindowsStandalone
{
    [STAThread]
    private static int Main()
    {
        try
        {
            var executable = PrepareBundle();
            var start = new ProcessStartInfo(executable);
            start.WorkingDirectory = Path.GetDirectoryName(executable);
            start.UseShellExecute = false;
            using (Process app = Process.Start(start))
            {
                app.WaitForExit();
                return app.ExitCode;
            }
        }
        catch (Exception error)
        {
            if (!(error is IOException || error is UnauthorizedAccessException ||
                  error is InvalidDataException || error is Win32Exception))
            {
                throw;
            }
            MessageBox.Show("Password Generator could not open its bundled files.\n\n" + error.Message,
                "Password Generator", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }

    private static string PrepareBundle()
    {
        string local = Environment.GetEnvironmentVariable("LOCALAPPDATA");
        if (String.IsNullOrEmpty(local))
        {
            local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        }
        string cache = Path.Combine(local, "Password Generator", "bundles");
        string installed = Path.Combine(cache, EmbeddedBundle.Id);
        string executable = Launcher(installed);
        if (File.Exists(executable))
        {
            return executable;
        }

        Directory.CreateDirectory(cache);
        string staging = Path.Combine(cache, "extract-" + Guid.NewGuid().ToString("N"));
        try
        {
            using (Stream data = typeof(WindowsStandalone).Assembly.GetManifestResourceStream("PasswordGenerator.Bundle"))
            {
                if (data == null)
                {
                    throw new InvalidDataException("The embedded ZIP is missing.");
                }
                using (var archive = new ZipArchive(data, ZipArchiveMode.Read))
                {
                    archive.ExtractToDirectory(staging);
                }
            }
            if (!File.Exists(Launcher(staging)))
            {
                throw new InvalidDataException("The embedded launcher is missing.");
            }
            try
            {
                Directory.Move(staging, installed);
            }
            catch (IOException)
            {
                if (!File.Exists(executable))
                {
                    throw;
                }
            }
        }
        finally
        {
            if (Directory.Exists(staging))
            {
                Directory.Delete(staging, true);
            }
        }
        return executable;
    }

    private static string Launcher(string root)
    {
        return Path.Combine(root, "Password Generator", "Password Generator.exe");
    }
}
