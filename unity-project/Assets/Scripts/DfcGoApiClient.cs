using System;
using System.Collections;
using System.Text;
using UnityEngine;
using UnityEngine.Networking;

namespace DfcUnity
{
    /// <summary>
    /// Unity 6 <-> Go Anti-Cheat Sunucusu (:8787) ve Supabase PostgreSQL 17 Canlı Köprüsü
    /// Güvenlik: İstemci tarafında yalnızca Publishable Key kullanılır (Secret Key asla yer almaz).
    /// </summary>
    public class DfcGoApiClient : MonoBehaviour
    {
        [Header("Endpoints (Loaded from environment variables when empty)")]
        public string goServerUrl = "http://127.0.0.1:8787";
        public string supabaseUrl = "";
        public string supabasePublishableKey = "";

        private void Awake()
        {
            if (string.IsNullOrEmpty(supabaseUrl))
            {
                supabaseUrl = Environment.GetEnvironmentVariable("SUPABASE_URL") ?? "";
            }
            if (string.IsNullOrEmpty(supabasePublishableKey))
            {
                supabasePublishableKey = Environment.GetEnvironmentVariable("SUPABASE_PUBLISHABLE_KEY") ?? "";
            }
        }

        public void FetchOnlineLeaderboard(Action<string> onSuccess, Action<string> onError = null)
        {
            StartCoroutine(GetRoutine($"{goServerUrl}/api/leaderboard", null, onSuccess, onError));
        }

        public void FetchSupabaseRivalsDirect(Action<string> onSuccess, Action<string> onError = null)
        {
            string url = $"{supabaseUrl}/rest/v1/online_arena_rivals?select=coach_handle,fighter_name,weight_class,elo_rating,wins,losses&order=elo_rating.desc";
            StartCoroutine(GetRoutine(url, supabasePublishableKey, onSuccess, onError));
        }

        private IEnumerator GetRoutine(string url, string apiKey, Action<string> onSuccess, Action<string> onError)
        {
            using var req = UnityWebRequest.Get(url);
            if (!string.IsNullOrEmpty(apiKey))
            {
                req.SetRequestHeader("apikey", apiKey);
            }
            req.timeout = 8;
            yield return req.SendWebRequest();

            if (req.result == UnityWebRequest.Result.Success)
            {
                onSuccess?.Invoke(req.downloadHandler.text);
            }
            else
            {
                onError?.Invoke(req.error);
            }
        }

        public void ValidateFighterBuild(string jsonPayload, Action<string> onSuccess, Action<string> onError = null)
        {
            StartCoroutine(PostJsonRoutine($"{goServerUrl}/api/validate-build", jsonPayload, onSuccess, onError));
        }

        private IEnumerator PostJsonRoutine(string url, string json, Action<string> onSuccess, Action<string> onError)
        {
            byte[] bodyRaw = Encoding.UTF8.GetBytes(json);
            using var req = new UnityWebRequest(url, "POST");
            req.uploadHandler = new UploadHandlerRaw(bodyRaw);
            req.downloadHandler = new DownloadHandlerBuffer();
            req.SetRequestHeader("Content-Type", "application/json");
            req.timeout = 8;
            yield return req.SendWebRequest();

            if (req.result == UnityWebRequest.Result.Success)
            {
                onSuccess?.Invoke(req.downloadHandler.text);
            }
            else
            {
                onError?.Invoke($"{req.responseCode}: {req.error}");
            }
        }
    }
}
