# -*- coding: utf-8 -*-
import numpy as np
import re
import json
import pandas as pd

def trimf(x, a, b, c):
    return np.maximum(0.0, np.minimum((x - a) / (b - a + 1e-9), (c - x) / (c - b + 1e-9)))

def trapmf(x, a, b, c, d):
    return np.maximum(0.0, np.minimum(np.minimum((x - a) / (b - a + 1e-9), 1.0), (d - x) / (d - c + 1e-9)))

def defuzzify_centroid(x_domain, mfx):
    num = np.sum(x_domain * mfx)
    den = np.sum(mfx)
    if den == 0:
        return 0.0
    return num / den

def load_rules, evaluate_applicant
(row, cfg):
    gagal_mutlak = False
    alasan_gugur = []
    detail = {}

    bk = cfg['bobot_khusus']
    bu = cfg['bobot_prioritas_umum']

    # C1
    c1_score = 0
    t_dtsen = str(row.get('aktif_dtsen', row.get('Aktif DTSEN', ''))).lower().strip()
    if 'aktif' in t_dtsen and 'tidak' not in t_dtsen:
        c1_score += bk['aktif_dtsen']

    match = re.search(r'\d+', str(row.get('desil_dtsen', row.get('Desil DTSEN', ''))))
    if match:
        d = int(match.group())
        if str(d) in bk['desil']:
            c1_score += bk['desil'][str(d)]
        elif d >= 5:
            gagal_mutlak = True
            alasan_gugur.append(f"Tereliminasi pada Desil {d} (Aturan: Desil 5-10 Gugur Mutlak)")

    t_kip = str(row.get('no_kip', row.get('No. KIP', ''))).strip()
    if t_kip not in ['-', '', '0', 'nan', 'None', 'Tidak Diketahui', 'Tidak Ada']:
        c1_score += bk['no_kip']

    t_kks = str(row.get('no_kks', row.get('No. KKS', ''))).strip()
    if t_kks not in ['-', '', '0', 'nan', 'None', 'Tidak Diketahui', 'Tidak Ada']:
        c1_score += bk['no_kks']

    detail['C1_Administrasi'] = c1_score

    # C2
    def kasta_pekerjaan(teks, is_ibu=False):
        t = str(teks).lower().strip()
        if any(k in t for k in ['belum', 'tidak bekerja', 'tidak diketahui']):
            return bu['P1']
        if is_ibu and 'ibu rumah tangga' in t:
            return bu['P1']
        if any(k in t for k in ['buruh', 'harian lepas', 'pembantu']):
            return bu['P2']
        if any(k in t for k in ['tukang', 'mekanik', 'sopir', 'penata', 'seniman']):
            return bu['P3']
        if any(k in t for k in ['dagang', 'pedagang', 'petani', 'pekebun', 'nelayan']):
            return bu['P4']
        if any(k in t for k in ['guru', 'bidan', 'karyawan', 'swasta', 'honorer', 'pensiunan']):
            return bu['P5']
        return bu['P6']

    p_ayah = kasta_pekerjaan(row.get('pekerjaan_ayah', row.get('Pekerjaan Ayah', '')), False)
    p_ibu = kasta_pekerjaan(row.get('pekerjaan_ibu', row.get('Pekerjaan Ibu', '')), True)

    def kasta_penghasilan(teks):
        t = str(teks).lower().strip()
        if 'tidak berpenghasilan' in t:
            return bu['P1']
        elif '<' in t or 'kurang' in t or '1.000.000' in t and '\u2013' not in t and '-' not in t:
            return bu['P2']
        elif '1.000.000' in t and '2.500.000' in t:
            return bu['P3']
        elif '2.500.001' in t:
            return bu['P4']
        else:
            return bu['P5']

    g_ayah = kasta_penghasilan(row.get('penghasilan_ayah', row.get('Penghasilan Ayah', '')))
    g_ibu = kasta_penghasilan(row.get('penghasilan_ibu', row.get('Penghasilan Ibu', '')))

    c2_score = p_ayah + p_ibu + g_ayah + g_ibu
    detail['C2_Ekonomi'] = c2_score

    # C3
    t_rumah = str(row.get('kepemilikan_rumah', row.get('Kepemilikan Rumah', ''))).lower()
    p_rumah = bu['P1'] if 'bebas sewa' in t_rumah or 'menumpang' in t_rumah else (bu['P2'] if 'kontrak' in t_rumah else bu['P3'])

    t_listrik = str(row.get('sumber_listrik', row.get('Sumber Listrik', ''))).lower()
    p_listrik = bu['P1'] if 'tidak ada' in t_listrik else (bu['P2'] if 'menumpang' in t_listrik else bu['P4'])

    t_tanah = str(row.get('luas_tanah', row.get('Luas Tanah', ''))).lower()
    p_tanah = bu['P1'] if 'tidak' in t_tanah else (bu['P2'] if 'sempit' in t_tanah else bu['P3'])

    t_bangunan = str(row.get('luas_bangunan', row.get('Luas Bangunan', ''))).lower()
    p_bangunan = bu['P1'] if 'sangat sempit' in t_bangunan else (bu['P2'] if 'kecil' in t_bangunan else bu['P3'])

    t_air = str(row.get('sumber_air', row.get('Sumber Air', ''))).lower()
    p_air = bu['P1'] if any(w in t_air for w in ['mata air', 'sungai', 'hujan']) else (bu['P2'] if 'sumur gali' in t_air else bu['P3'])

    t_mck = str(row.get('mck', row.get('MCK', ''))).lower()
    p_mck = bu['P1'] if 'berbagi' in t_mck else (bu['P2'] if 'diluar' in t_mck else bu['P3'])

    c3_score = p_rumah + p_listrik + p_tanah + p_bangunan + p_air + p_mck
    detail['C3_Hunian'] = c3_score

    # C4
    t_prestasi = str(row.get('prestasi_siswa', row.get('Prestasi Siswa', ''))).lower()
    p_prestasi = bu['P1'] if 'nasional' in t_prestasi else (bu['P2'] if 'provinsi' in t_prestasi else bu['P4'])

    t_tanggungan = str(row.get('jumlah_tanggungan', row.get('Jumlah Tanggungan', ''))).lower().strip()
    p_tanggungan = bu['P1'] if '>6' in t_tanggungan or '6' in t_tanggungan else (bu['P2'] if '5' in t_tanggungan else bu['P4'])

    jarak_val = float(row.get('jarak_pusat_kota', row.get('Jarak Pusat Kota (KM)', 0)))
    if jarak_val > 30:
        p_jarak = bu['P1']
    elif jarak_val >= 21:
        p_jarak = bu['P2']
    elif jarak_val >= 11:
        p_jarak = bu['P3']
    elif jarak_val >= 5:
        p_jarak = bu['P4']
    else:
        p_jarak = bu['P5']

    c4_score = p_prestasi + p_tanggungan + p_jarak
    detail['C4_Beban_Dan_Jarak'] = c4_score

    skor_total = c1_score + c2_score + c3_score + c4_score

    if gagal_mutlak:
        indeks_fuzzy = 0.0
        kategori_fdss = "TIDAK MEMENUHI SYARAT"
    else:
        x = np.linspace(0, 1, 100)
        skor_norm = np.clip((skor_total - 100) / 750, 0.0, 1.0)

        kurang_layak = trapmf(x, 0, 0, 0.35, 0.45)
        dipertimbangkan = trimf(x, 0.35, 0.48, 0.60)
        layak = trimf(x, 0.50, 0.68, 0.80)
        sangat_layak = trapmf(x, 0.70, 0.82, 1.0, 1.0)

        mu_kl = trapmf(skor_norm, 0, 0, 0.35, 0.45)
        mu_dp = trimf(skor_norm, 0.35, 0.48, 0.60)
        mu_ly = trimf(skor_norm, 0.50, 0.68, 0.80)
        mu_sl = trapmf(skor_norm, 0.70, 0.82, 1.0, 1.0)

        aggregated = np.maximum(
            np.minimum(mu_kl, kurang_layak),
            np.maximum(
                np.minimum(mu_dp, dipertimbangkan),
                np.maximum(
                    np.minimum(mu_ly, layak),
                    np.minimum(mu_sl, sangat_layak)
                )
            )
        )

        indeks_fuzzy = defuzzify_centroid(x, aggregated)
        if indeks_fuzzy == 0.0:
            indeks_fuzzy = float(skor_norm)

        fm = cfg['fuzzy_membership']
        if indeks_fuzzy >= fm['sangat_layak_min']:
            kategori_fdss = "SANGAT LAYAK"
        elif indeks_fuzzy >= fm['layak_min']:
            kategori_fdss = "LAYAK"
        elif indeks_fuzzy >= fm['dipertimbangkan_min']:
            kategori_fdss = "DIPERTIMBANGKAN"
        else:
            kategori_fdss = "KURANG LAYAK"

    return {
        'Skor_Pakar': skor_total,
        'Indeks_Fuzzy': round(indeks_fuzzy, 4),
        'Kategori_FDSS': kategori_fdss,
        'Flag_Gugur': 1 if gagal_mutlak else 0,
        'Keterangan_Pakar': "; ".join(alasan_gugur) if alasan_gugur else "Memenuhi Syarat Administratif",
        'Rincian_JSON': json.dumps(detail)
    }
