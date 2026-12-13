// Steam Launch Options: "<game>\LobbyBrowser\OrbitSteam.exe" %command%
// Keep Steam's protected launcher, working directory, environment and game options.
// No shell is involved. Orbit failing to start must never prevent the game launching.
using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Windows.Forms;

internal static class OrbitSteam
{
    private static string Quote(string value)
    {
        var s = new StringBuilder("\"");
        int slashes = 0;
        foreach (char ch in value)
        {
            if (ch == '\\') { ++slashes; continue; }
            if (ch == '"') s.Append('\\', slashes + 1);
            s.Append('\\', slashes).Append(ch);
            slashes = 0;
        }
        return s.Append('\\', slashes * 2).Append('"').ToString();
    }

    private static int Main(string[] args)
    {
        string folder = AppDomain.CurrentDomain.BaseDirectory;
        string official = Path.GetFullPath(Path.Combine(folder, "..", "start_protected_game.exe"));
        try
        {
            if (args.Length == 0 || !String.Equals(Path.GetFullPath(args[0]), official,
                                                   StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("Expected the Steam launch command for Helldivers 2.");
            var start = new ProcessStartInfo(official, String.Join(" ", args.Skip(1).Select(Quote)));
            start.UseShellExecute = false;
            using (var game = Process.Start(start))
            {
                try
                {
                    var orbit = new ProcessStartInfo(Path.Combine(folder, "OrbitHD2.exe"), "--follow-game");
                    orbit.UseShellExecute = false;
                    orbit.WorkingDirectory = folder;
                    using (Process.Start(orbit)) {}
                }
                catch (Exception error)
                {
                    try { File.WriteAllText(Path.Combine(folder, "orbit-launch-error.txt"), error.Message); }
                    catch (Exception) {}
                }
                game.WaitForExit();
                return game.ExitCode;
            }
        }
        catch (Exception error)
        {
            MessageBox.Show(error.Message + "\n\nStart through Steam. Clear the game's Launch Options to return to the regular launch.",
                            "Orbit HD2", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return 1;
        }
    }
}
