// ============================================================================
// DFC v5.0 KARAKTER & ZENGİN KOZMETİK OLUŞTURUCU (FighterCreator)
// - Boy kullanıcı tarafından seçilir -> Başlangıç Kilosu ve Reach boyla orantılı gelir!
// - 9 Özenli Saç Stili, 7 Photoshop Dövme Paketi, 5 Üst Kıyafet, 6 Baş/Sakal Aksesuarı,
//   8 Dövüş Şortu Tasarımı (canlı 3D GPU önizlemeli!).
// ============================================================================
import React from 'react';
import {
  calculateDynamicWeight,
  calculateProportionalReach,
  calculateProportionalWeight,
  getWeightClass,
  MAX_HEIGHT_CM,
  MIN_HEIGHT_CM,
} from '../engine/anthropometrics';
import type {
  FighterCosmetics,
  FighterFaceStyle,
  FighterHeadAccessory,
  FighterOutfitStyle,
  FighterProfile,
} from '../types/game';

interface FighterCreatorProps {
  fighter: FighterProfile;
  isCareerStarted: boolean;
  onUpdateFighter: (next: FighterProfile) => void;
}

const SKIN_TONES = ['#f3cfb6', '#e3b393', '#cf9672', '#b57b56', '#8a5638', '#593622'];
const HAIR_COLORS = ['#09090b', '#2c1d12', '#78350f', '#facc15', '#f5f5f5', '#dc2626', '#06b6d4'];
const GEAR_COLORS = [
  '#09090b',
  '#dc2626',
  '#ea580c',
  '#2563eb',
  '#16a34a',
  '#eab308',
  '#7c3aed',
  '#f5f5f5',
];

export const FighterCreator: React.FC<FighterCreatorProps> = ({
  fighter,
  isCareerStarted,
  onUpdateFighter,
}) => {
  const weightClass = getWeightClass(fighter.weightKg);
  const activeOutfit: FighterOutfitStyle =
    fighter.cosmetics.outfitStyle ??
    (fighter.cosmetics.walkoutHoodie ? 'street_hoodie' : 'shirtless');
  const activeHeadAcc: FighterHeadAccessory = fighter.cosmetics.headAccessory ?? 'both';

  const handleHeightChange = (newHeight: number) => {
    const clamped = Math.min(MAX_HEIGHT_CM, Math.max(MIN_HEIGHT_CM, newHeight));
    const naturalW = calculateProportionalWeight(clamped);
    const reach = calculateProportionalReach(clamped);
    const dynWeight = calculateDynamicWeight(naturalW, fighter.musclePct, fighter.bodyFatPct);

    onUpdateFighter({
      ...fighter,
      heightCm: clamped,
      naturalWeightKg: naturalW,
      weightKg: dynWeight,
      reachCm: reach,
    });
  };

  const updateCosmetic = <K extends keyof FighterCosmetics>(
    key: K,
    val: FighterCosmetics[K]
  ) => {
    onUpdateFighter({
      ...fighter,
      cosmetics: {
        ...fighter.cosmetics,
        [key]: val,
      },
    });
  };

  const handleTattooSelect = (val: FighterCosmetics['tattooStyle']) => {
    // Dövme seçildiğinde üst kıyafet gövdeyi kapatıyorsa otomatik Üstsüz (Shirtless) yap ki dövme 3D'de ANINDA görünsün!
    const coversTorso =
      activeOutfit === 'street_hoodie' ||
      activeOutfit === 'rashguard' ||
      activeOutfit === 'sambo_kurtka';
    const nextOutfit: FighterOutfitStyle = val !== 'none' && coversTorso ? 'shirtless' : activeOutfit;

    onUpdateFighter({
      ...fighter,
      cosmetics: {
        ...fighter.cosmetics,
        tattooStyle: val,
        outfitStyle: nextOutfit,
        walkoutHoodie: nextOutfit === 'street_hoodie',
      },
    });
  };

  const handleOutfitSelect = (val: FighterOutfitStyle) => {
    onUpdateFighter({
      ...fighter,
      cosmetics: {
        ...fighter.cosmetics,
        outfitStyle: val,
        walkoutHoodie: val === 'street_hoodie',
      },
    });
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      <div className="noir-card">
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: '12px',
          }}
        >
          <span className="comic-badge">DÖVÜŞÇÜ KİMLİĞİ &amp; FİZİKSEL İSKELET</span>
          <span className="comic-badge comic-badge-amber">{weightClass.nameTr}</span>
        </div>

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
            gap: '12px',
          }}
        >
          <div>
            <label style={{ fontSize: '0.75rem', color: '#9ca3af', fontWeight: 800 }}>
              DÖVÜŞÇÜ ADI
            </label>
            <input
              className="noir-input"
              maxLength={28}
              value={fighter.name}
              onChange={(e) =>
                onUpdateFighter({ ...fighter, name: e.target.value.replace(/[<>]/g, '') })
              }
            />
          </div>
          <div>
            <label style={{ fontSize: '0.75rem', color: '#9ca3af', fontWeight: 800 }}>
              KAFES LAKABI
            </label>
            <input
              className="noir-input"
              maxLength={32}
              value={fighter.nickname}
              onChange={(e) =>
                onUpdateFighter({ ...fighter, nickname: e.target.value.replace(/[<>]/g, '') })
              }
            />
          </div>
          <div>
            <label style={{ fontSize: '0.75rem', color: '#9ca3af', fontWeight: 800 }}>
              GARD DURUŞU
            </label>
            <select
              className="noir-select"
              value={fighter.stance}
              onChange={(e) =>
                onUpdateFighter({
                  ...fighter,
                  stance: e.target.value === 'southpaw' ? 'southpaw' : 'orthodox',
                })
              }
            >
              <option value="orthodox">Orthodox (Sol Ön Gard)</option>
              <option value="southpaw">Southpaw (Ters / Sağ Ön Gard)</option>
            </select>
          </div>
        </div>

        {/* BOY SEÇİMİ -> ORANTILI KİLO */}
        <div
          style={{
            marginTop: '16px',
            padding: '14px',
            background: '#07070a',
            border: '1px solid #3f3f46',
            borderRadius: '10px',
          }}
        >
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              marginBottom: '6px',
              flexWrap: 'wrap',
              gap: '6px',
            }}
          >
            <span style={{ fontWeight: 900, fontSize: '0.9rem' }}>
              KARAKTER BOYU: <span style={{ color: '#ff9f1c' }}>{fighter.heightCm} cm</span>
            </span>
            <span style={{ fontSize: '0.8rem', color: '#a3e635', fontWeight: 800 }}>
              Doğal İskelet: {fighter.naturalWeightKg} kg | Güncel: {fighter.weightKg} kg | Reach:{' '}
              {fighter.reachCm} cm
            </span>
          </div>
          <input
            type="range"
            min={MIN_HEIGHT_CM}
            max={MAX_HEIGHT_CM}
            value={fighter.heightCm}
            disabled={isCareerStarted}
            onChange={(e) => handleHeightChange(Number(e.target.value))}
            style={{
              width: '100%',
              accentColor: '#ff2a2a',
              cursor: isCareerStarted ? 'not-allowed' : 'pointer',
            }}
          />
          <p style={{ fontSize: '0.76rem', color: '#9ca3af', marginTop: '6px' }}>
            {isCareerStarted
              ? 'Not: Kariyer başladıktan sonra kemik boyu sabitlenir. Kaslanma, zayıflama ve vücut hatlarını KOÇ KAMPI sekmesinden şekillendirebilirsin.'
              : 'Boy seçildiğinde başlangıç kilosu ve kol açıklığı orantılı belirlenir. Kas, yağ ve diyet değişimleri 3D vücut hatlarında canlı görünür!'}
          </p>
        </div>
      </div>

      {/* KOZMETİK ÖZELLEŞTİRME PANELİ (v5.0) */}
      <div className="noir-card">
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: '8px',
            marginBottom: '12px',
          }}
        >
          <span className="comic-badge comic-badge-red">
            KOZMETİK ATÖLYESİ • 4 YÜZ / 11 SAÇ / 7 PHOTOSHOP DÖVME / 5 KIYAFET / 8 ŞORT
          </span>
          <span style={{ fontSize: '0.72rem', color: '#38bdf8', fontWeight: 800 }}>
            İpucu: Sırt dövmeleri için 3D ekranda "ARKA / DÖVME" kamerasına tıkla!
          </span>
        </div>

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
            gap: '14px',
          }}
        >
          {/* Ten Rengi */}
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 800, color: '#9ca3af', marginBottom: '6px' }}>
              TEN RENGİ
            </div>
            <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
              {SKIN_TONES.map((hex) => (
                <button
                  key={hex}
                  type="button"
                  aria-label={`Ten rengi ${hex}`}
                  onClick={() => updateCosmetic('skinTone', hex)}
                  style={{
                    width: 28,
                    height: 28,
                    borderRadius: '50%',
                    background: hex,
                    border:
                      fighter.cosmetics.skinTone === hex
                        ? '3px solid #ffffff'
                        : '1px solid #3f3f46',
                    cursor: 'pointer',
                  }}
                />
              ))}
            </div>
          </div>

          {/* 4 İnsan Yüz Tipi */}
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 800, color: '#38bdf8', marginBottom: '6px' }}>
              İNSAN YÜZÜ &amp; ÇENE YAPISI (4 MODEL)
            </div>
            <select
              className="noir-select"
              aria-label="İnsan Yüz Tipi"
              value={fighter.cosmetics.faceStyle ?? 'classic_athletic'}
              onChange={(e) =>
                updateCosmetic('faceStyle', e.target.value as FighterFaceStyle)
              }
            >
              <option value="classic_athletic">Keskin Elmacık / Atletik Dövüşçü (DfovzGjCRTP)</option>
              <option value="broad_heavy">Geniş Çene &amp; Ağır Sıklet Savaşçı</option>
              <option value="sharp_lean">Dar Açılı &amp; Hızlı Striker</option>
              <option value="veteran">Tecrübeli Savaşçı (Kırık Burun &amp; Sert Kaş)</option>
            </select>
          </div>

          {/* 11 Saç Stili */}
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 800, color: '#9ca3af', marginBottom: '6px' }}>
              SAÇ STİLİ (11 MODEL)
            </div>
            <select
              className="noir-select"
              aria-label="Saç Stili"
              value={fighter.cosmetics.hairStyle}
              onChange={(e) =>
                updateCosmetic('hairStyle', e.target.value as FighterCosmetics['hairStyle'])
              }
            >
              <option value="topknot">Shaved-Sides Topknot (DfovzGjCRTP İmza)</option>
              <option value="undercut_slick">Undercut Slick Back (Geriye Taralı Modern)</option>
              <option value="curly_crop">Fade Kıvırcık Crop (Curly Taper)</option>
              <option value="mullet">Mullet (Diego Lopes Stili)</option>
              <option value="mohawk">Keskin Kafes Mohawk (Sivri)</option>
              <option value="dreads">Uzun Dreadlocks (Rasta)</option>
              <option value="afro_fade">Yüksek Afro Fade</option>
              <option value="braids">Sıkı Örgülü Cornrow Braids</option>
              <option value="spiky">Dikenli Sokak Stili</option>
              <option value="buzz">Kısa Askeri Buzz</option>
              <option value="bald">Kazınmış (Bald)</option>
            </select>
          </div>

          {/* Saç & Sakal Rengi */}
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 800, color: '#9ca3af', marginBottom: '6px' }}>
              SAÇ &amp; SAKAL RENGİ
            </div>
            <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
              {HAIR_COLORS.map((hex) => (
                <button
                  key={hex}
                  type="button"
                  aria-label={`Saç rengi ${hex}`}
                  onClick={() => updateCosmetic('hairColor', hex)}
                  style={{
                    width: 28,
                    height: 28,
                    borderRadius: '6px',
                    background: hex,
                    border:
                      fighter.cosmetics.hairColor === hex
                        ? '3px solid #ff9f1c'
                        : '1px solid #52525b',
                    cursor: 'pointer',
                  }}
                />
              ))}
            </div>
          </div>

          {/* 7 Photoshop Dövme Paketi */}
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 800, color: '#f59e0b', marginBottom: '6px' }}>
              DÖVME PAKETİ (7 PHOTOSHOP TASARIM)
            </div>
            <select
              className="noir-select"
              aria-label="Dövme Paketi"
              value={fighter.cosmetics.tattooStyle}
              onChange={(e) =>
                handleTattooSelect(e.target.value as FighterCosmetics['tattooStyle'])
              }
            >
              <option value="irezumi_torso">Japon Irezumi Ejder &amp; Lotus (Gövde+Kol+Sırt)</option>
              <option value="chest_script">IRON CORNER Gotik Göğüs &amp; Hançer</option>
              <option value="wolf_chest">Uluyan Kurt &amp; Ay Göğüs + Pençe Kol</option>
              <option value="full_sleeve">Tam Kol Ejder &amp; Dalga (Full Sleeve)</option>
              <option value="tribal_back">Polinezya / Maori Tam Sırt &amp; Omuz</option>
              <option value="cyber_ink">Cyber-Punk Neon Mavi Devre (Göğüs+Kol)</option>
              <option value="dagestan_eagle">Dağıstan Çift Başlı Kartal &amp; Sırt Arma</option>
              <option value="none">Dövmesiz</option>
            </select>
          </div>

          {/* 5 Üst Kıyafet */}
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 800, color: '#9ca3af', marginBottom: '6px' }}>
              ÜST KIYAFET &amp; KAFES ZIRHI (5 TİP)
            </div>
            <select
              className="noir-select"
              aria-label="Üst Kıyafet"
              value={activeOutfit}
              onChange={(e) => handleOutfitSelect(e.target.value as FighterOutfitStyle)}
            >
              <option value="shirtless">Üstsüz (Dövmeler &amp; Kas Hatları Açık)</option>
              <option value="muay_mongkhon">Muay Thai Pra Jiad Kol Bantları (Dövme Açık)</option>
              <option value="rashguard">BJJ / No-Gi Sıkı Rashguard Üst</option>
              <option value="sambo_kurtka">Combat Sambo Kurtka Ceketi &amp; Kemer</option>
              <option value="street_hoodie">BROK Sokak-Noir Track Hoodie (Neon Şeritli • Vitrin)</option>
            </select>
          </div>

          {/* 6 Baş & Yüz Aksesuarı */}
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 800, color: '#9ca3af', marginBottom: '6px' }}>
              BAŞ &amp; YÜZ AKSESUARI (SAKAL / BAND)
            </div>
            <select
              className="noir-select"
              aria-label="Baş Aksesuarı"
              value={activeHeadAcc}
              onChange={(e) =>
                updateCosmetic('headAccessory', e.target.value as FighterHeadAccessory)
              }
            >
              <option value="nose_bandage">Burun Bandajı (DfovzGjCRTP Sokak Dövüşçüsü)</option>
              <option value="both">Alın Bandı + Burun Bandajı</option>
              <option value="goatee_only">Çizgili Keçi Sakal + Bıyık (Goatee)</option>
              <option value="goatee_headband">Keçi Sakal + Çift Kuyruklu Alın Bandı</option>
              <option value="beard_headband">Tam Savaşçı Sakal + Alın Bandı</option>
              <option value="beard_only">Tam Savaşçı Sakalı (Dağıstan/Viking)</option>
              <option value="red_headband">Sadece Çift Kuyruklu Alın Bandı</option>
              <option value="none">Aksesuarsız Sade Yüz</option>
            </select>
          </div>

          {/* 8 Şort Kesimi */}
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 800, color: '#9ca3af', marginBottom: '6px' }}>
              DÖVÜŞ ŞORTU TASARIMI (8 STİL)
            </div>
            <select
              className="noir-select"
              aria-label="Şort Tasarımı"
              value={fighter.cosmetics.shortsStyle}
              onChange={(e) =>
                updateCosmetic('shortsStyle', e.target.value as FighterCosmetics['shortsStyle'])
              }
            >
              <option value="muay_web">Muay Thai Örümcek Nakışlı (NSR Stili)</option>
              <option value="tiger_thai">Kaplan Pençesi Muay Thai Şortu</option>
              <option value="samurai_oni">Samuray Seigaiha Dalga Şortu</option>
              <option value="camo_cage">Kafes Taktiksel Kamuflaj Şort</option>
              <option value="mexican_mma">Meksika Kemerli MMA Şortu</option>
              <option value="terracotta_kb">Kickboks Yırtmaçlı Şort</option>
              <option value="vale_tudo">BJJ / Vale Tudo Sıkı Şort</option>
              <option value="noir_gold">DFC Şampiyonluk Siyah-Altın</option>
            </select>
          </div>

          {/* Şort Ana Rengi */}
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 800, color: '#9ca3af', marginBottom: '6px' }}>
              ŞORT &amp; KIYAFET ANA RENGİ
            </div>
            <div style={{ display: 'flex', gap: '7px', flexWrap: 'wrap' }}>
              {GEAR_COLORS.map((hex) => (
                <button
                  key={hex}
                  type="button"
                  onClick={() => updateCosmetic('shortsPrimaryColor', hex)}
                  style={{
                    width: 26,
                    height: 26,
                    borderRadius: '6px',
                    background: hex,
                    border:
                      fighter.cosmetics.shortsPrimaryColor === hex
                        ? '3px solid #ffffff'
                        : '1px solid #52525b',
                    cursor: 'pointer',
                  }}
                />
              ))}
            </div>
          </div>

          {/* Şort Şerit & Eldiven Rengi */}
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 800, color: '#9ca3af', marginBottom: '6px' }}>
              ELDİVEN, BAND &amp; ŞERİT RENGİ
            </div>
            <div style={{ display: 'flex', gap: '7px', flexWrap: 'wrap' }}>
              {GEAR_COLORS.map((hex) => (
                <button
                  key={hex}
                  type="button"
                  onClick={() => {
                    onUpdateFighter({
                      ...fighter,
                      cosmetics: {
                        ...fighter.cosmetics,
                        gloveColor: hex,
                        shortsAccentColor: hex,
                      },
                    });
                  }}
                  style={{
                    width: 26,
                    height: 26,
                    borderRadius: '6px',
                    background: hex,
                    border:
                      fighter.cosmetics.gloveColor === hex
                        ? '3px solid #a3e635'
                        : '1px solid #52525b',
                    cursor: 'pointer',
                  }}
                />
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
