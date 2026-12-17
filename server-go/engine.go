package main

import (
	"errors"
	"fmt"
	"math"
	"strings"
)

type FighterStats struct {
	Striking  int `json:"striking"`
	Grappling int `json:"grappling"`
	Wrestling int `json:"wrestling"`
	Cardio    int `json:"cardio"`
	Chin      int `json:"chin"`
	Speed     int `json:"speed"`
}

type ValidateBuildRequest struct {
	Name       string       `json:"name"`
	HeightCm   int          `json:"heightCm"`
	WeightKg   float64      `json:"weightKg"`
	MusclePct  float64      `json:"musclePct"`
	BodyFatPct float64      `json:"bodyFatPct"`
	RestPct    float64      `json:"restPct"`
	SkillCount int          `json:"skillCount"`
	Stats      FighterStats `json:"stats"`
}

type ValidateBuildResponse struct {
	Valid          bool     `json:"valid"`
	ServerVerified bool     `json:"serverVerified"`
	PowerRating    int      `json:"powerRating"`
	MobilityScore  int      `json:"mobilityScore"`
	AnimSpeedMult  float64  `json:"animSpeedMult"`
	WeightClass    string   `json:"weightClass"`
	Warnings       []string `json:"warnings"`
}

type LeaderboardEntry struct {
	Rank        int     `json:"rank"`
	CoachHandle string  `json:"coachHandle"`
	FighterName string  `json:"fighterName"`
	WeightClass string  `json:"weightClass"`
	EloRating   int     `json:"eloRating"`
	Wins        int     `json:"wins"`
	Losses      int     `json:"losses"`
}

func ClassifyWeight(kg float64) string {
	switch {
	case kg <= 56.7:
		return "Sinek Sıklet"
	case kg <= 61.2:
		return "Horoz Sıklet"
	case kg <= 65.8:
		return "Tüy Sıklet"
	case kg <= 70.3:
		return "Hafif Sıklet"
	case kg <= 77.1:
		return "Yarı Orta Sıklet"
	case kg <= 83.9:
		return "Orta Sıklet"
	case kg <= 93.0:
		return "Yarı Ağır Sıklet"
	default:
		return "Ağır Sıklet"
	}
}

// ValidateFighterBuild: Anti-Cheat sunucu taraflı dövüşçü istatistik & biyomekanik doğrulayıcı
func ValidateFighterBuild(req ValidateBuildRequest) (ValidateBuildResponse, error) {
	cleanName := strings.TrimSpace(req.Name)
	if len(cleanName) < 2 || len(cleanName) > 32 || strings.ContainsAny(cleanName, "<>\"'") {
		return ValidateBuildResponse{}, errors.New("geçersiz veya güvenli olmayan dövüşçü adı")
	}
	if req.HeightCm < 160 || req.HeightCm > 208 {
		return ValidateBuildResponse{}, errors.New("boy sınırları (160-208 cm) dışında hileli veri tespit edildi")
	}
	if req.WeightKg < 50.0 || req.WeightKg > 140.0 {
		return ValidateBuildResponse{}, errors.New("kilo sınırları (50-140 kg) dışında hileli veri tespit edildi")
	}
	if req.MusclePct < 22.0 || req.MusclePct > 60.0 {
		return ValidateBuildResponse{}, errors.New("kas oranı sınırları (%22-%60) dışında veri")
	}
	if req.BodyFatPct < 5.0 || req.BodyFatPct > 35.0 {
		return ValidateBuildResponse{}, errors.New("yağ oranı sınırları (%5-%35) dışında veri")
	}
	if req.RestPct < 0.0 || req.RestPct > 100.0 {
		return ValidateBuildResponse{}, errors.New("dinlenme yüzdesi 0-100 aralığında olmalıdır")
	}
	if req.SkillCount < 1 || req.SkillCount > 25 {
		return ValidateBuildResponse{}, errors.New("açılan skill sayısı geçersiz")
	}

	stats := []int{
		req.Stats.Striking,
		req.Stats.Grappling,
		req.Stats.Wrestling,
		req.Stats.Cardio,
		req.Stats.Chin,
		req.Stats.Speed,
	}
	sum := 0
	for _, v := range stats {
		if v < 20 || v > 100 {
			return ValidateBuildResponse{}, fmt.Errorf("istatistik değeri (20-100) sınır dışı: %d", v)
		}
		sum += v
	}

	// Boya göre beklenen doğal kilodan aşırı sapma (imkânsız boy/kilo hilesi) kontrolü
	meters := float64(req.HeightCm) / 100.0
	naturalKg := 23.35 * meters * meters
	if math.Abs(req.WeightKg-naturalKg) > 32.0 {
		return ValidateBuildResponse{}, errors.New("boy ve kilo orantısı biyolojik sınırların dışında")
	}

	warnings := []string{}
	excessMuscle := math.Max(0, req.MusclePct-43.0)
	excessFat := math.Max(0, req.BodyFatPct-14.5)
	leanBonus := math.Max(0, 14.0-req.BodyFatPct) * 0.8
	cardioGain := float64(req.Stats.Cardio-35)*0.38 + float64(req.Stats.Speed-35)*0.32
	restPen := math.Max(0, 60.0-req.RestPct) * 0.35
	mobility := math.Max(18.0, math.Min(100.0, 72.0+cardioGain+leanBonus-excessMuscle*3.15-excessFat*2.1-restPen))
	animSpeed := math.Max(0.70, math.Min(1.24, 0.74+(mobility/100.0)*0.48-excessMuscle*0.012))

	if req.MusclePct >= 46.0 {
		warnings = append(warnings, "Aşırı kas kütlesi hareket kabiliyetini düşürüyor ve oksijen yakımını hızlandırıyor!")
	}
	if req.RestPct < 55.0 {
		warnings = append(warnings, "Dövüşçü yorgun: Online PvP maçına çıkmadan önce dinlenme önerilir.")
	}

	power := int(math.Round(float64(sum)/6.0 + float64(req.SkillCount)*1.8))

	return ValidateBuildResponse{
		Valid:          true,
		ServerVerified: true,
		PowerRating:    power,
		MobilityScore:  int(math.Round(mobility)),
		AnimSpeedMult:  math.Round(animSpeed*100) / 100,
		WeightClass:    ClassifyWeight(req.WeightKg),
		Warnings:       warnings,
	}, nil
}

// CalculateNextElo: Standart K=32 Satranç/MMA ELO güncellemesi
func CalculateNextElo(playerElo int, opponentElo int, won bool) int {
	expected := 1.0 / (1.0 + math.Pow(10.0, float64(opponentElo-playerElo)/400.0))
	actual := 0.0
	if won {
		actual = 1.0
	}
	next := float64(playerElo) + 32.0*(actual-expected)
	clamped := int(math.Round(next))
	if clamped < 100 {
		return 100
	}
	if clamped > 4500 {
		return 4500
	}
	return clamped
}

// ChoreographExchangeRequest: Gerçek zamanlı Go kombo/koreografi & adaptif rakip sayacı çözücüsü
type ChoreographExchangeRequest struct {
	AttackerWeightKg float64  `json:"attackerWeightKg"`
	AttackerMuscle   float64  `json:"attackerMusclePct"`
	AttackerFatPct   float64  `json:"attackerFatPct"`
	AttackerRestPct  float64  `json:"attackerRestPct"`
	AttackerStamina  float64  `json:"attackerStaminaRatio"`
	AttackerCategory string   `json:"attackerCategory"` // "striking" | "kick" | "grappling" | "clinch"
	EffortMode       string   `json:"effortMode"`       // "conserve" | "normal" | "extra_effort"
	PlayerPower      int      `json:"playerPower"`
	OpponentPower    int      `json:"opponentPower"`
	DefenderWeightKg float64  `json:"defenderWeightKg"`
	DefenderMobility float64  `json:"defenderMobilityScore"`
	DefenderChinMult float64  `json:"defenderChinMult"`
	OrgTier          int      `json:"orgTier"` // 1, 2, 3
	RecentCategories []string `json:"recentCategories"`
}

type ChoreographExchangeResponse struct {
	RecommendedClip    string  `json:"recommendedClip"`
	PairedDefenderClip string  `json:"pairedDefenderClip"`
	PairDistance       float64 `json:"pairDistance"`
	KnockbackMeters    float64 `json:"knockbackMeters"`
	HitstopFrames      int     `json:"hitstopFrames"`
	GrappleExertion    float64 `json:"grappleExertionMult"`
	ExtraEffortBonus   float64 `json:"extraEffortDamageMult"`
	AdaptiveCountered  bool    `json:"adaptiveCountered"`
	AdaptiveNote       string  `json:"adaptiveNote"`
}

func ComputeGrappleExertionMult(restPct, musclePct, bodyFatPct float64) float64 {
	if restPct <= 0 {
		restPct = 90
	}
	if bodyFatPct <= 0 {
		bodyFatPct = 14
	}
	restDef := math.Max(0, 75.0-restPct) / 75.0 * 0.50
	bulkTax := math.Max(0, musclePct-43.0) * 0.045
	fatTax := math.Max(0, bodyFatPct-18.5) * 0.055
	return math.Round(math.Min(2.40, 1.0+restDef+bulkTax+fatTax)*100) / 100
}

func SolveChoreographExchange(req ChoreographExchangeRequest) (ChoreographExchangeResponse, error) {
	if req.AttackerWeightKg < 50 || req.AttackerWeightKg > 145 || req.DefenderWeightKg < 50 || req.DefenderWeightKg > 145 {
		return ChoreographExchangeResponse{}, errors.New("geçersiz dövüşçü ağırlığı")
	}
	if req.OrgTier < 1 || req.OrgTier > 3 {
		return ChoreographExchangeResponse{}, errors.New("geçersiz lig seviyesi (1-3)")
	}
	stam := math.Max(0.1, math.Min(1.0, req.AttackerStamina))
	mob := math.Max(15.0, math.Min(100.0, req.DefenderMobility))
	chin := math.Max(0.6, math.Min(1.3, req.DefenderChinMult))
	if chin == 0 {
		chin = 1.0
	}

	grappleExertion := ComputeGrappleExertionMult(req.AttackerRestPct, req.AttackerMuscle, req.AttackerFatPct)
	extraEffortDmgMult := 1.0
	if req.EffortMode == "extra_effort" && stam > 0.22 {
		powerGap := math.Max(0, float64(req.OpponentPower-req.PlayerPower))
		gapScale := math.Max(0.25, math.Min(1.0, 1.0-powerGap*0.032))
		extraEffortDmgMult = math.Round((1.0+0.26*gapScale)*100) / 100
	} else if req.EffortMode == "conserve" {
		extraEffortDmgMult = 0.86
	}

	// Adaptif Yapay Zeka (2. ve 3. Lig): Oyuncu son 3 hamlede aynı kategoriyi tekrarladıysa rakip okur ve kontra yapar!
	repeated := 0
	for _, cat := range req.RecentCategories {
		if cat == req.AttackerCategory {
			repeated++
		}
	}
	if req.OrgTier >= 2 && repeated >= 2 {
		switch req.AttackerCategory {
		case "striking", "kick":
			return ChoreographExchangeResponse{
				RecommendedClip:    "SingleLeg_Atk",
				PairedDefenderClip: "SingleLeg_Def",
				PairDistance:       1.05,
				KnockbackMeters:    0.18,
				HitstopFrames:      4,
				GrappleExertion:    grappleExertion,
				ExtraEffortBonus:   extraEffortDmgMult,
				AdaptiveCountered:  true,
				AdaptiveNote:       "Rakip tekrarlanan ayakta vuruş ritmini okudu -> Tek Bacak Dalışı (Single-Leg) kontrası!",
			}, nil
		case "grappling", "clinch":
			return ChoreographExchangeResponse{
				RecommendedClip:    "SprawlDefend_Def",
				PairedDefenderClip: "SprawlDefend_Atk",
				PairDistance:       0.98,
				KnockbackMeters:    0.26,
				HitstopFrames:      4,
				GrappleExertion:    grappleExertion,
				ExtraEffortBonus:   extraEffortDmgMult,
				AdaptiveCountered:  true,
				AdaptiveNote:       "Rakip üst üste yere alma denemesini sezdi -> Sprawl savunması & diz kontrası!",
			}, nil
		}
	}

	// C++20 dfc_solve_strike_impulse ile matematiksel uyumlu kinetik itme hesabı
	massRatio := math.Max(0.75, math.Min(1.38, req.AttackerWeightKg/req.DefenderWeightKg))
	excessMuscle := math.Max(0, req.AttackerMuscle-43.0)
	powerBonus := 1.0 + math.Max(0, req.AttackerMuscle-35.0)*0.018
	speedFactor := math.Max(0.74, 1.08-excessMuscle*0.020)

	cat := strings.ToLower(strings.TrimSpace(req.AttackerCategory))
	resp := ChoreographExchangeResponse{
		GrappleExertion:   grappleExertion,
		ExtraEffortBonus:  extraEffortDmgMult,
		AdaptiveCountered: false,
		AdaptiveNote:      "Kinetik zincir normal akışta doğrulandı.",
	}

	switch cat {
	case "kick":
		resp.RecommendedClip = "Combo_OneTwoLowKick"
		if stam > 0.72 {
			resp.RecommendedClip = "FlyingKnee_Atk"
			resp.PairedDefenderClip = "FlyingKnee_Def"
			resp.PairDistance = 1.32
		}
		resp.KnockbackMeters = math.Round(math.Min(0.85, 0.24*massRatio*powerBonus*speedFactor*(1.12-(mob/100.0)*0.22)/chin)*100) / 100
		resp.HitstopFrames = 5
	case "grappling":
		if stam > 0.65 {
			resp.RecommendedClip = "HipThrow_Atk"
			resp.PairedDefenderClip = "HipThrow_Def"
			resp.PairDistance = 0.68
			resp.HitstopFrames = 5
		} else if stam < 0.35 {
			resp.RecommendedClip = "KimuraLock_Atk"
			resp.PairedDefenderClip = "KimuraLock_Def"
			resp.PairDistance = 0.72
			resp.HitstopFrames = 4
		} else {
			resp.RecommendedClip = "RearNakedChoke_Atk"
			resp.PairedDefenderClip = "RearNakedChoke_Def"
			resp.PairDistance = 0.42
			resp.HitstopFrames = 4
		}
		resp.KnockbackMeters = 0.14
	case "clinch":
		resp.RecommendedClip = "ClinchUppercut_Atk"
		resp.PairedDefenderClip = "ClinchUppercut_Def"
		resp.PairDistance = 0.58
		resp.KnockbackMeters = 0.16
		resp.HitstopFrames = 4
	default:
		if stam > 0.60 {
			resp.RecommendedClip = "Combo_JabCrossHook"
		} else {
			resp.RecommendedClip = "SupermanPunch"
		}
		resp.KnockbackMeters = math.Round(math.Min(0.75, 0.18*massRatio*powerBonus*speedFactor*(1.10-(mob/100.0)*0.25)/chin)*100) / 100
		resp.HitstopFrames = 4
	}
	return resp, nil
}
