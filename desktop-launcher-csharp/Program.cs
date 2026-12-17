using System.Diagnostics;

namespace DfcLauncher;

/// <summary>
/// DFC: Dark Fight Championship — Yerel C# (.NET 9) Masaüstü Başlatıcı
/// Go yetkili maç sunucusunu (server-go) ve Web/Masaüstü istemcisini güvenli şekilde başlatır.
/// </summary>
public static class Program
{
    public static int Main(string[] args)
    {
        Console.OutputEncoding = System.Text.Encoding.UTF8;
        Console.WriteLine("==========================================================");
        Console.WriteLine("  DFC // DARK FIGHT CHAMPIONSHIP — MASAÜSTÜ BAŞLATICI     ");
        Console.WriteLine("==========================================================");

        string baseDir = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", ".."));
        if (!Directory.Exists(Path.Combine(baseDir, "client")))
        {
            baseDir = Directory.GetCurrentDirectory();
        }

        if (args.Contains("--check"))
        {
            bool hasClient = Directory.Exists(Path.Combine(baseDir, "client"));
            bool hasGoServer = Directory.Exists(Path.Combine(baseDir, "server-go"));
            bool hasSupabase = Directory.Exists(Path.Combine(baseDir, "supabase"));
            Console.WriteLine($"[DOĞRULAMA] Kök Dizin: {baseDir}");
            Console.WriteLine($"[DOĞRULAMA] Client: {hasClient} | Go Sunucu: {hasGoServer} | Supabase: {hasSupabase}");
            return (hasClient && hasGoServer && hasSupabase) ? 0 : 1;
        }

        try
        {
            string serverDir = Path.Combine(baseDir, "server-go");
            if (Directory.Exists(serverDir))
            {
                Console.WriteLine("[1/2] Go Yetkili Simülasyon ve Eşleştirme Sunucusu başlatılıyor (:8787)...");
                Process.Start(new ProcessStartInfo
                {
                    FileName = "go",
                    Arguments = "run .",
                    WorkingDirectory = serverDir,
                    UseShellExecute = false,
                    CreateNoWindow = false
                });
            }

            string clientDir = Path.Combine(baseDir, "client");
            if (Directory.Exists(clientDir))
            {
                Console.WriteLine("[2/2] DFC İstemcisi başlatılıyor (http://localhost:5173)...");
                Process.Start(new ProcessStartInfo
                {
                    FileName = OperatingSystem.IsWindows() ? "cmd.exe" : "npm",
                    Arguments = OperatingSystem.IsWindows() ? "/c npm run dev -- --open" : "run dev -- --open",
                    WorkingDirectory = clientDir,
                    UseShellExecute = false
                });
            }

            Console.WriteLine("[HAZIR] DFC masaüstü ortamı aktif. Kapatmak için pencereleri sonlandırabilirsiniz.");
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine($"[HATA] Başlatma sırasında sorun oluştu: {ex.Message}");
            return 2;
        }
    }
}
