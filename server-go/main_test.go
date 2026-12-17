package main

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestValidateFighterBuild_ValidAndAntiCheat(t *testing.T) {
	validReq := ValidateBuildRequest{
		Name:       "Kuzgun",
		HeightCm:   182,
		WeightKg:   78.5,
		MusclePct:  41.0,
		BodyFatPct: 12.5,
		RestPct:    95.0,
		SkillCount: 5,
		Stats: FighterStats{
			Striking:  65,
			Grappling: 58,
			Wrestling: 60,
			Cardio:    64,
			Chin:      62,
			Speed:     61,
		},
	}

	resp, err := ValidateFighterBuild(validReq)
	if err != nil {
		t.Fatalf("expected valid build to pass, got error: %v", err)
	}
	if !resp.Valid || !resp.ServerVerified || resp.PowerRating <= 0 {
		t.Fatalf("unexpected validation response: %+v", resp)
	}

	// Anti-cheat 1: XSS / HTML injection in name
	xssReq := validReq
	xssReq.Name = "<script>alert(1)</script>"
	if _, err := ValidateFighterBuild(xssReq); err == nil {
		t.Fatal("expected XSS payload in fighter name to be rejected")
	}

	// Anti-cheat 2: Impossible stat tampering (999 striking)
	statCheat := validReq
	statCheat.Stats.Striking = 999
	if _, err := ValidateFighterBuild(statCheat); err == nil {
		t.Fatal("expected tampered stat > 100 to be rejected")
	}

	// Anti-cheat 3: Biological height/weight tampering (205cm & 51kg)
	bioCheat := validReq
	bioCheat.HeightCm = 205
	bioCheat.WeightKg = 51.0
	if _, err := ValidateFighterBuild(bioCheat); err == nil {
		t.Fatal("expected impossible height/weight ratio to be rejected")
	}
}

func TestCalculateNextElo(t *testing.T) {
	winElo := CalculateNextElo(1000, 1050, true)
	if winElo <= 1000 {
		t.Fatalf("expected ELO gain on win, got %d", winElo)
	}
	lossElo := CalculateNextElo(1000, 950, false)
	if lossElo >= 1000 {
		t.Fatalf("expected ELO drop on loss, got %d", lossElo)
	}
}

func TestHttpEndpointsAndSecurityHeaders(t *testing.T) {
	mux := NewServerMux()

	// 1. Health & Security Headers + Evil CORS Origin Rejection
	req := httptest.NewRequest(http.MethodGet, "/api/health", nil)
	req.Header.Set("Origin", "https://evil-attacker.example")
	rec := httptest.NewRecorder()
	mux.ServeHTTP(rec, req)

	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200 OK on /api/health, got %d", rec.Code)
	}
	if rec.Header().Get("Access-Control-Allow-Origin") != "" {
		t.Fatal("expected untrusted CORS origin to be blocked")
	}
	if rec.Header().Get("X-Content-Type-Options") != "nosniff" {
		t.Fatal("missing X-Content-Type-Options security header")
	}

	// 2. Reject unknown JSON fields on /api/validate-build
	badPayload := []byte(`{"name":"Kuzgun","isAdmin":true}`)
	req2 := httptest.NewRequest(http.MethodPost, "/api/validate-build", bytes.NewReader(badPayload))
	rec2 := httptest.NewRecorder()
	mux.ServeHTTP(rec2, req2)
	if rec2.Code != http.StatusBadRequest {
		t.Fatalf("expected 400 Bad Request for unknown JSON field injection, got %d", rec2.Code)
	}

	// 3. Leaderboard JSON array
	req3 := httptest.NewRequest(http.MethodGet, "/api/leaderboard", nil)
	rec3 := httptest.NewRecorder()
	mux.ServeHTTP(rec3, req3)
	if rec3.Code != http.StatusOK {
		t.Fatalf("expected 200 OK on /api/leaderboard, got %d", rec3.Code)
	}
	var board []LeaderboardEntry
	if err := json.Unmarshal(rec3.Body.Bytes(), &board); err != nil || len(board) == 0 {
		t.Fatalf("invalid leaderboard payload: %v", err)
	}

	// 4. Real-time Choreography & Adaptive Counter AI (/api/choreograph-exchange)
	choreoPayload := []byte(`{"attackerWeightKg":82,"attackerMusclePct":49,"attackerFatPct":24,"attackerRestPct":40,"attackerStaminaRatio":0.85,"attackerCategory":"striking","effortMode":"extra_effort","playerPower":55,"opponentPower":75,"defenderWeightKg":79,"defenderMobilityScore":72,"defenderChinMult":1.0,"orgTier":3,"recentCategories":["striking","striking"]}`)
	req4 := httptest.NewRequest(http.MethodPost, "/api/choreograph-exchange", bytes.NewReader(choreoPayload))
	rec4 := httptest.NewRecorder()
	mux.ServeHTTP(rec4, req4)
	if rec4.Code != http.StatusOK {
		t.Fatalf("expected 200 OK on /api/choreograph-exchange, got %d", rec4.Code)
	}
	var choreo ChoreographExchangeResponse
	if err := json.Unmarshal(rec4.Body.Bytes(), &choreo); err != nil {
		t.Fatalf("invalid choreograph response: %v", err)
	}
	if !choreo.AdaptiveCountered || choreo.RecommendedClip != "SingleLeg_Atk" {
		t.Fatalf("expected Tier 3 adaptive counter to repeated striking, got %+v", choreo)
	}
	if choreo.GrappleExertion <= 1.5 || choreo.ExtraEffortBonus >= 1.25 {
		t.Fatalf("expected high grapple exertion & opponent-scaled extra effort cap, got %+v", choreo)
	}

	// 5. Security hardening on /api/online/settle (reject unknown fields + invalid ELO bounds + CSP headers)
	if rec.Header().Get("Content-Security-Policy") != "default-src 'none'" {
		t.Fatal("missing CSP security header")
	}
	badSettle := httptest.NewRequest(http.MethodPost, "/api/online/settle", bytes.NewReader([]byte(`{"playerElo":1200,"opponentElo":1200,"won":true,"hack":1}`)))
	recBadSettle := httptest.NewRecorder()
	mux.ServeHTTP(recBadSettle, badSettle)
	if recBadSettle.Code != http.StatusBadRequest {
		t.Fatalf("expected 400 for unknown field in /api/online/settle, got %d", recBadSettle.Code)
	}
	tamperElo := httptest.NewRequest(http.MethodPost, "/api/online/settle", bytes.NewReader([]byte(`{"playerElo":999999,"opponentElo":1200,"won":true}`)))
	recTamper := httptest.NewRecorder()
	mux.ServeHTTP(recTamper, tamperElo)
	if recTamper.Code != http.StatusUnprocessableEntity {
		t.Fatalf("expected 422 for out-of-range ELO, got %d", recTamper.Code)
	}
}

func TestSolveChoreographExchange_KineticChains(t *testing.T) {
	resp, err := SolveChoreographExchange(ChoreographExchangeRequest{
		AttackerWeightKg: 84,
		AttackerMuscle:   44,
		AttackerFatPct:   12,
		AttackerRestPct:  95,
		AttackerStamina:  0.88,
		AttackerCategory: "kick",
		EffortMode:       "normal",
		PlayerPower:      65,
		OpponentPower:    65,
		DefenderWeightKg: 77,
		DefenderMobility: 68,
		DefenderChinMult: 0.95,
		OrgTier:          1,
		RecentCategories: []string{"grappling"},
	})
	if err != nil {
		t.Fatalf("unexpected choreograph error: %v", err)
	}
	if resp.RecommendedClip != "FlyingKnee_Atk" || resp.PairedDefenderClip != "FlyingKnee_Def" || resp.KnockbackMeters <= 0.15 {
		t.Fatalf("unexpected kick choreography result: %+v", resp)
	}
}
