package main

import (
	"bufio"
	"encoding/json"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strings"
	"sync"
	"time"

	"golang.org/x/time/rate"
)

func loadDotEnv(path string) {
	f, err := os.Open(path)
	if err != nil {
		return
	}
	defer f.Close()

	scanner := bufio.NewScanner(f)
	for scanner.Scan() {
		line := strings.TrimSpace(scanner.Text())
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		parts := strings.SplitN(line, "=", 2)
		if len(parts) != 2 {
			continue
		}
		key := strings.TrimSpace(parts[0])
		val := strings.Trim(strings.TrimSpace(parts[1]), `"'`)
		if os.Getenv(key) == "" {
			_ = os.Setenv(key, val)
		}
	}
}

type ipLimiterEntry struct {
	limiter  *rate.Limiter
	lastSeen time.Time
}

var (
	rateMu   sync.Mutex
	limiters = make(map[string]*ipLimiterEntry)
)

func allowRequest(ip string) bool {
	now := time.Now()
	rateMu.Lock()
	defer rateMu.Unlock()

	if len(limiters) > 2048 {
		for k, v := range limiters {
			if now.Sub(v.lastSeen) > 10*time.Minute {
				delete(limiters, k)
			}
		}
		if len(limiters) > 4096 {
			limiters = make(map[string]*ipLimiterEntry)
		}
	}

	entry, exists := limiters[ip]
	if !exists {
		entry = &ipLimiterEntry{
			limiter:  rate.NewLimiter(rate.Every(time.Second), 60),
			lastSeen: now,
		}
		limiters[ip] = entry
	} else {
		entry.lastSeen = now
	}
	return entry.limiter.Allow()
}

func securityMiddleware(next http.HandlerFunc) http.HandlerFunc {
	allowedOrigins := map[string]bool{
		"http://localhost:5173": true,
		"http://127.0.0.1:5173": true,
		"http://localhost:4173": true,
		"https://localhost":     true,
	}

	return func(w http.ResponseWriter, r *http.Request) {
		origin := r.Header.Get("Origin")
		if allowedOrigins[origin] {
			w.Header().Set("Access-Control-Allow-Origin", origin)
		}
		w.Header().Set("Vary", "Origin")
		w.Header().Set("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
		w.Header().Set("Access-Control-Allow-Headers", "Content-Type, Authorization")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("X-Frame-Options", "DENY")
		w.Header().Set("Referrer-Policy", "no-referrer")
		w.Header().Set("Content-Security-Policy", "default-src 'none'")
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("Content-Type", "application/json; charset=utf-8")

		if r.Method == http.MethodOptions {
			w.WriteHeader(http.StatusNoContent)
			return
		}

		ip, _, err := net.SplitHostPort(r.RemoteAddr)
		if err != nil {
			ip = r.RemoteAddr
		}
		if !allowRequest(ip) {
			w.WriteHeader(http.StatusTooManyRequests)
			_ = json.NewEncoder(w).Encode(map[string]string{"error": "çok fazla istek gönderildi (rate limit)"})
			return
		}

		r.Body = http.MaxBytesReader(w, r.Body, 32*1024)
		next(w, r)
	}
}

func handleHealth(w http.ResponseWriter, _ *http.Request) {
	_ = json.NewEncoder(w).Encode(map[string]any{
		"status":         "ok",
		"service":        "dfc-go-authoritative-server",
		"version":        "6.0",
		"supabaseSynced": os.Getenv("SUPABASE_URL") != "",
	})
}

func handleValidateBuild(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		w.WriteHeader(http.StatusMethodNotAllowed)
		return
	}
	var req ValidateBuildRequest
	dec := json.NewDecoder(r.Body)
	dec.DisallowUnknownFields()
	if err := dec.Decode(&req); err != nil {
		w.WriteHeader(http.StatusBadRequest)
		_ = json.NewEncoder(w).Encode(map[string]string{"error": "geçersiz JSON yükü"})
		return
	}

	resp, err := ValidateFighterBuild(req)
	if err != nil {
		w.WriteHeader(http.StatusUnprocessableEntity)
		_ = json.NewEncoder(w).Encode(map[string]any{
			"valid": false,
			"error": err.Error(),
		})
		return
	}

	_ = json.NewEncoder(w).Encode(resp)
}

type supabaseRivalRow struct {
	CoachHandle string `json:"coach_handle"`
	FighterName string `json:"fighter_name"`
	WeightClass string `json:"weight_class"`
	EloRating   int    `json:"elo_rating"`
	Wins        int    `json:"wins"`
	Losses      int    `json:"losses"`
}

func fetchSupabaseLeaderboard() ([]LeaderboardEntry, bool) {
	sbURL := os.Getenv("SUPABASE_URL")
	sbKey := os.Getenv("SUPABASE_PUBLISHABLE_KEY")
	if sbURL == "" || sbKey == "" {
		return nil, false
	}

	client := &http.Client{Timeout: 3 * time.Second}
	req, err := http.NewRequest(
		http.MethodGet,
		strings.TrimRight(sbURL, "/")+"/rest/v1/online_arena_rivals?select=coach_handle,fighter_name,weight_class,elo_rating,wins,losses&order=elo_rating.desc&limit=10",
		nil,
	)
	if err != nil {
		return nil, false
	}
	req.Header.Set("apikey", sbKey)
	req.Header.Set("Accept", "application/json")

	res, err := client.Do(req)
	if err != nil || res.StatusCode != http.StatusOK {
		return nil, false
	}
	defer res.Body.Close()

	body, err := io.ReadAll(io.LimitReader(res.Body, 64*1024))
	if err != nil {
		return nil, false
	}
	var rows []supabaseRivalRow
	if err := json.Unmarshal(body, &rows); err != nil || len(rows) == 0 {
		return nil, false
	}

	board := make([]LeaderboardEntry, 0, len(rows))
	for i, r := range rows {
		board = append(board, LeaderboardEntry{
			Rank:        i + 1,
			CoachHandle: r.CoachHandle,
			FighterName: r.FighterName,
			WeightClass: r.WeightClass,
			EloRating:   r.EloRating,
			Wins:        r.Wins,
			Losses:      r.Losses,
		})
	}
	return board, true
}

func handleLeaderboard(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		w.WriteHeader(http.StatusMethodNotAllowed)
		return
	}
	if liveBoard, ok := fetchSupabaseLeaderboard(); ok {
		_ = json.NewEncoder(w).Encode(liveBoard)
		return
	}

	board := []LeaderboardEntry{
		{Rank: 1, CoachHandle: "@wvwt9I0J_Apex", FighterName: "Kara Monolit", WeightClass: "Orta Sıklet", EloRating: 1840, Wins: 34, Losses: 2},
		{Rank: 2, CoachHandle: "@DagestanCorner", FighterName: "Zaur Smesh", WeightClass: "Yarı Orta Sıklet", EloRating: 1690, Wins: 27, Losses: 4},
		{Rank: 3, CoachHandle: "@BangkokKru_Online", FighterName: "Tawanchai PK", WeightClass: "Hafif Sıklet", EloRating: 1580, Wins: 22, Losses: 6},
		{Rank: 4, CoachHandle: "@AnadoluDemir_TR", FighterName: "Bora Yiğit", WeightClass: "Yarı Orta Sıklet", EloRating: 1120, Wins: 12, Losses: 7},
	}
	_ = json.NewEncoder(w).Encode(board)
}

type SettleOnlineRequest struct {
	PlayerElo   int  `json:"playerElo"`
	OpponentElo int  `json:"opponentElo"`
	Won         bool `json:"won"`
}

func handleSettleOnline(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		w.WriteHeader(http.StatusMethodNotAllowed)
		return
	}
	var req SettleOnlineRequest
	dec := json.NewDecoder(r.Body)
	dec.DisallowUnknownFields()
	if err := dec.Decode(&req); err != nil {
		w.WriteHeader(http.StatusBadRequest)
		_ = json.NewEncoder(w).Encode(map[string]string{"error": "geçersiz ELO JSON yükü"})
		return
	}
	if req.PlayerElo < 100 || req.PlayerElo > 4500 || req.OpponentElo < 100 || req.OpponentElo > 4500 {
		w.WriteHeader(http.StatusUnprocessableEntity)
		_ = json.NewEncoder(w).Encode(map[string]string{"error": "ELO değeri 100-4500 aralığında olmalıdır"})
		return
	}
	nextElo := CalculateNextElo(req.PlayerElo, req.OpponentElo, req.Won)
	_ = json.NewEncoder(w).Encode(map[string]any{
		"previousElo": req.PlayerElo,
		"nextElo":     nextElo,
		"delta":       nextElo - req.PlayerElo,
	})
}

func handleChoreographExchange(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		w.WriteHeader(http.StatusMethodNotAllowed)
		return
	}
	var req ChoreographExchangeRequest
	dec := json.NewDecoder(r.Body)
	dec.DisallowUnknownFields()
	if err := dec.Decode(&req); err != nil {
		w.WriteHeader(http.StatusBadRequest)
		_ = json.NewEncoder(w).Encode(map[string]string{"error": "geçersiz koreografi JSON yükü"})
		return
	}
	resp, err := SolveChoreographExchange(req)
	if err != nil {
		w.WriteHeader(http.StatusUnprocessableEntity)
		_ = json.NewEncoder(w).Encode(map[string]string{"error": err.Error()})
		return
	}
	_ = json.NewEncoder(w).Encode(resp)
}

func NewServerMux() *http.ServeMux {
	mux := http.NewServeMux()
	mux.HandleFunc("/api/health", securityMiddleware(handleHealth))
	mux.HandleFunc("/api/validate-build", securityMiddleware(handleValidateBuild))
	mux.HandleFunc("/api/choreograph-exchange", securityMiddleware(handleChoreographExchange))
	mux.HandleFunc("/api/leaderboard", securityMiddleware(handleLeaderboard))
	mux.HandleFunc("/api/online/settle", securityMiddleware(handleSettleOnline))
	return mux
}

func main() {
	loadDotEnv(".env")
	port := os.Getenv("PORT")
	if port == "" {
		port = "8787"
	}
	srv := &http.Server{
		Addr:              "127.0.0.1:" + port,
		Handler:           NewServerMux(),
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      10 * time.Second,
		IdleTimeout:       30 * time.Second,
	}
	log.Printf("[DFC GO SUNUCU] Anti-Cheat & Supabase Bulut API aktif -> http://127.0.0.1:%s", port)
	if err := srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
		log.Fatalf("sunucu hatası: %v", err)
	}
}
