# -*- coding: utf-8 -*-
import streamlit as st
import sqlite3
import json
import os
import shutil
import hashlib
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
from fdss_engine import hitung_fdss_sejati

st.set_page_config(page_title="SPK KIP Kuliah - Universitas Lembah Dempo", layout="wide", initial_sidebar_state="expanded")

DB_PATH = 'data_kip_persisten.db'
CONFIG_PATH = 'rules_config.json'
BACKUP_DIR = '../05_SISTEM_UPDATE_AMAN/backup_otomatis'

def hash_pwd(password):
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def load_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "bobot_khusus": {"aktif_dtsen": 100, "no_kip": 100, "no_kks": 100, "desil": {"1": 150, "2": 100, "3": 70, "4": 30}},
        "bobot_prioritas_umum": {"P1": 30, "P2": 25, "P3": 20, "P4": 15, "P5": 10, "P6": 5},
        "fuzzy_membership": {"sangat_layak_min": 0.75, "layak_min": 0.55, "dipertimbangkan_min": 0.40}
    }

def save_config(cfg):
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=4)
    # Backup otomatis
    os.makedirs(BACKUP_DIR, exist_ok=True)
    backup_file = os.path.join(BACKUP_DIR, f"rules_config_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(backup_file, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=4)

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Memastikan tabel users & sesi login dasar
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
    st.session_state['user_role'] = 'public'
    st.session_state['username'] = ''

st.markdown("""
<style>
.main-title { text-align: center; color: #1E3A8A; font-weight: bold; margin-bottom: 5px; }
.sub-title { text-align: center; color: #4B5563; margin-bottom: 25px; }
.portal-header { background-color: #F3F4F6; padding: 15px; border-radius: 8px; margin-bottom: 20px; border-left: 5px solid #1E3A8A; }
</style>
""", unsafe_allow_html=True)

st.markdown("<h1 class='main-title'>🎓 SPK SELEKSI KIP KULIAH</h1>", unsafe_allow_html=True)
st.markdown("<h4 class='sub-title'>Universitas Lembah Dempo - Berbasis Fuzzy Decision Support System (FDSS)</h4>", unsafe_allow_html=True)

# Sidebar Login & Menu Portal
with st.sidebar:
    st.image("https://img.icons8.com/education/100/000000/university.png", width=100)
    st.title("🔑 Portal Akses")

    if not st.session_state['logged_in']:
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.button("Masuk Sistem"):
            conn = get_db_connection()
            hpwd = hash_pwd(password)
            user = conn.execute("SELECT * FROM users WHERE username=? AND password_hash=?", (username, hpwd)).fetchone()
            conn.close()
            if user:
                st.session_state['logged_in'] = True
                st.session_state['user_role'] = user['role']
                st.session_state['username'] = user['username']
                st.success(f"Selamat datang, {user['nama_lengkap']}!")
                st.rerun()
            else:
                st.error("Kredensial tidak valid!")
    else:
        st.info(f"User: {st.session_state['username']} ({st.session_state['user_role'].upper()})")
        if st.button("Keluar / Logout"):
            st.session_state['logged_in'] = False
            st.session_state['user_role'] = 'public'
            st.session_state['username'] = ''
            st.rerun()

    st.divider()
    st.write("**Pilih Portal Menu:**")
    role_options = ["1. Portal Publik (Transparansi)"]
    if st.session_state['logged_in']:
        role_options.append("2. Portal Calon Pendaftar")
        if st.session_state['user_role'] in ['operator', 'admin']:
            role_options.append("3. Portal Operator Kemahasiswaan")
        if st.session_state['user_role'] == 'admin':
            role_options.append("4. Portal Administrator Utama")

    pilihan_portal = st.radio("Navigasi Portal:", role_options)

# --- MAIN PORTALS ---

# 1. PORTAL PUBLIK
if pilihan_portal.startswith("1"):
    st.markdown("<div class='portal-header'><h3>📢 Portal Publik & Transparansi Hasil</h3></div>", unsafe_allow_html=True)

    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("🔍 Cek Status Kelulusan Anda")
        search_id = st.text_input("Masukkan No. Pendaftaran (Contoh: KIP2026-0001)").strip()
        if search_id:
            conn = get_db_connection()
            query = """
                SELECT c.no_pendaftaran, c.nama_siswa, c.asal_sekolah, c.prodi,
                       h.skor_pakar, h.indeks_fuzzy, h.kategori_keputusan, h.flag_gugur, h.keterangan
                FROM calon_pendaftar c
                LEFT JOIN hasil_evaluasi_fdss h ON c.no_pendaftaran = h.no_pendaftaran
                WHERE c.no_pendaftaran = ?
            """
            res = conn.execute(query, (search_id,)).fetchone()
            conn.close()

            if res:
                st.success("Data Pendaftar Ditemukan!")
                st.write(f"**Nama Siswa:** {res['nama_siswa']}")
                st.write(f"**Asal Sekolah:** {res['asal_sekolah']}")
                st.write(f"**Pilihan Prodi:** {res['prodi']}")
                st.write(f"**Skor Evaluasi:** {res['skor_pakar']}")
                st.write(f"**Indeks Fuzzy:** {res['indeks_fuzzy']}")

                # Penanda keputusan
                if res['flag_gugur'] == 1:
                    st.error(f"STATUS: TIDAK LULUS SELEKSI ({res['keterangan']})")
                else:
                    st.info(f"STATUS REKOMENDASI: {res['kategori_keputusan']}")
            else:
                st.warning("Nomor pendaftaran tidak cocok atau belum terdaftar.")

    with col2:
        st.subheader("📈 Statistik Kelayakan & Distribusi Penerima")
        conn = get_db_connection()
        df_plot = pd.read_sql_query("""
            SELECT kategori_keputusan, COUNT(*) as jumlah
            FROM hasil_evaluasi_fdss
            GROUP BY kategori_keputusan
        """, conn)
        conn.close()

        if not df_plot.empty:
            fig, ax = plt.subplots(figsize=(6, 3.5))
            sns.barplot(data=df_plot, x='jumlah', y='kategori_keputusan', palette='viridis', ax=ax)
            ax.set_title("Grafik Distribusi Keputusan FDSS Pakar", fontsize=10, fontweight='bold')
            ax.set_xlabel("Jumlah Mahasiswa")
            ax.set_ylabel("Hasil Keputusan")
            st.pyplot(fig)
        else:
            st.write("Tidak ada statistik evaluasi tersedia saat ini.")


# 2. PORTAL PENDAFTAR
elif pilihan_portal.startswith("2"):
    st.markdown("<div class='portal-header'><h3>📝 Portal Calon Pendaftar (Form Mandiri)</h3></div>", unsafe_allow_html=True)

    st.write("Lengkapi formulir pendaftaran di bawah ini untuk langsung mengevaluasi tingkat kelayakan Anda secara real-time.")

    with st.form("form_pendaftaran"):
        c1, c2 = st.columns(2)
        with c1:
            no_pend = st.text_input("No Pendaftaran (Format KIP2026-XXXX)", f"KIP2026-{np.random.randint(1000, 9999)}")
            nik = st.text_input("NIK (16 Digit)", "167201...")
            nama = st.text_input("Nama Lengkap Siswa")
            sekolah = st.text_input("Asal Sekolah")
            prodi = st.selectbox("Pilihan Prodi", ['Informatika', 'Sistem Informasi', 'Manajemen', 'Akuntansi', 'Bisnis Digital'])
            dtsen = st.selectbox("Status Aktif DTSEN", ["Aktif", "Tidak Aktif"])
            desil = st.selectbox("Desil DTSEN", ["Desil 1", "Desil 2", "Desil 3", "Desil 4", "Desil 5", "Desil 7", "Bukan Peserta DTKS"])
            no_kip = st.text_input("No. Kartu Indonesia Pintar (KIP) - Isi '-' jika tidak ada", "-")
            no_kks = st.text_input("No. Kartu Keluarga Sejahtera (KKS) - Isi '-' jika tidak ada", "-")
            p_ayah = st.text_input("Pekerjaan Ayah", "Buruh Tani")
            p_ibu = st.text_input("Pekerjaan Ibu", "Ibu Rumah Tangga")
        with c2:
            g_ayah = st.selectbox("Penghasilan Ayah", ['Tidak Berpenghasilan', '< Rp 1.000.000 / bulan', 'Rp 1.000.000 – Rp 2.500.000 / bulan', 'Rp 2.500.001 – Rp 4.000.000 / bulan', '> Rp 4.000.000 / bulan'])
            g_ibu = st.selectbox("Penghasilan Ibu", ['Tidak Berpenghasilan', '< Rp 1.000.000 / bulan', 'Rp 1.000.000 – Rp 2.500.000 / bulan', 'Rp 2.500.001 – Rp 4.000.000 / bulan', '> Rp 4.000.000 / bulan'])
            rumah = st.selectbox("Kepemilikan Rumah", ['Bebas Sewa / Menumpang', 'Kontrak / Sewa', 'Milik Sendiri', 'Rumah Dinas'])
            listrik = st.selectbox("Sumber Listrik", ['Tidak Ada Listrik', 'Menumpang (Sambungan dari pihak lain)', 'Genset / Mandiri', 'PLN'])
            luas_t = st.selectbox("Luas Tanah", ['Tidak Memiliki Tanah (0 M2)', 'Sangat Sempit / Padat (< 50 M2)', 'Sederhana / Standar Subsidi (50-100 M2)', 'Menengah Luas (101-200 M2)', 'Sangat Luas (> 200 M2)'])
            luas_b = st.selectbox("Luas Bangunan", ['Sangat Sempit / Hunian Darurat (< 21 M2)', 'Kecil / Standar MBR (21 - 36 M2)', 'Sederhana Menengah (37-60 M2)', 'Menengah Luas (61-100 M2)', 'Besar (> 100 M2)'])
            air = st.selectbox("Sumber Air Bersih", ['Mata Air', 'Sungai / Danau / Waduk', 'Air Hujan', 'Sumur Gali Terlindung', 'Sumur Bor / Pompa Listrik', 'Leding / PDAM'])
            mck = st.selectbox("Fasilitas MCK", ['Berbagi Pakai', 'Kepemilikan Sendiri Diluar', 'Kepemilikan Sendiri Didalam'])
            prestasi = st.selectbox("Prestasi Akademik / Non-Akademik", ['Tingkat Nasional', 'Tingkat Provinsi', 'Tingkat Kabupaten/Kota', 'Tingkat Sekolah', 'Tidak Ada Prestasi'])
            tanggungan = st.selectbox("Jumlah Tanggungan Orang Tua", ['>6', '5', '4', '3', '2', '1'])
            jarak = st.slider("Jarak Domisili ke Pusat Kota (KM)", 1, 100, 15)

        submit = st.form_submit_button("Kirim Pendaftaran & Hitung Indeks Fuzzy")

        if submit:
            cfg = load_config()
            pendaftar_row = {
                'No_Pendaftaran': no_pend, 'NIK': nik, 'Nama Siswa': nama, 'Asal Sekolah': sekolah,
                'Pilihan Prodi 1': prodi, 'Aktif DTSEN': dtsen, 'Desil DTSEN': desil, 'No. KIP': no_kip, 'No. KKS': no_kks,
                'Pekerjaan Ayah': p_ayah, 'Pekerjaan Ibu': p_ibu, 'Penghasilan Ayah': g_ayah, 'Penghasilan Ibu': g_ibu,
                'Kepemilikan Rumah': rumah, 'Sumber Listrik': listrik, 'Luas Tanah': luas_t, 'Luas Bangunan': luas_b,
                'Sumber Air': air, 'MCK': mck, 'Prestasi Siswa': prestasi, 'Jumlah Tanggungan': tanggungan, 'Jarak Pusat Kota (KM)': jarak
            }

            # Hitung fuzzy real-time
            eval_res = hitung_fdss_sejati(pendaftar_row, cfg)

            # Simpan database
            conn = get_db_connection()
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            try:
                conn.execute("""
                    INSERT OR REPLACE INTO calon_pendaftar (
                        no_pendaftaran, nik, nama_siswa, asal_sekolah, prodi, aktif_dtsen, desil_dtsen,
                        no_kip, no_kks, pekerjaan_ayah, pekerjaan_ibu, penghasilan_ayah, penghasilan_ibu,
                        kepemilikan_rumah, sumber_listrik, luas_tanah, luas_bangunan, sumber_air, mck,
                        prestasi_siswa, jumlah_tanggungan, jarak_pusat_kota, status_verifikasi, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    no_pend, nik, nama, sekolah, prodi, dtsen, desil, no_kip, no_kks,
                    p_ayah, p_ibu, g_ayah, g_ibu, rumah, listrik, luas_t, luas_b, air, mck,
                    prestasi, tanggungan, float(jarak), 'Menunggu Verifikasi', now_str
                ))

                conn.execute("""
                    INSERT OR REPLACE INTO hasil_evaluasi_fdss (
                        no_pendaftaran, skor_pakar, indeks_fuzzy, kategori_keputusan,
                        flag_gugur, keterangan, rincian_json, evaluated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    no_pend, float(eval_res['Skor_Pakar']), float(eval_res['Indeks_Fuzzy']),
                    eval_res['Kategori_FDSS'], int(eval_res['Flag_Gugur']),
                    eval_res['Keterangan_Pakar'], eval_res['Rincian_JSON'], now_str
                ))
                conn.commit()
                st.success(f"Pendaftaran berhasil disimpan! Indeks Kelayakan Fuzzy: {eval_res['Indeks_Fuzzy']} ({eval_res['Kategori_FDSS']})")
            except Exception as e:
                st.error(f"Gagal menyimpan pendaftaran: {e}")
            finally:
                conn.close()


# 3. PORTAL OPERATOR
elif pilihan_portal.startswith("3"):
    st.markdown("<div class='portal-header'><h3>🔍 Portal Operator Kemahasiswaan (Verifikasi & What-If)</h3></div>", unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📋 Verifikasi Berkas Lapangan", "🎛️ Simulasi What-If (Kuota & Ambang Batas)"])

    with tab1:
        conn = get_db_connection()
        pendaftar_list = conn.execute("SELECT * FROM calon_pendaftar WHERE status_verifikasi = 'Menunggu Verifikasi'").fetchall()
        conn.close()

        if pendaftar_list:
            st.write(f"Terdapat **{len(pendaftar_list)}** pendaftar baru yang menunggu proses validasi fisik lapangan:")
            for p in pendaftar_list:
                with st.expander(f"No: {p['no_pendaftaran']} - {p['nama_siswa']} ({p['asal_sekolah']})"):
                    st.write(f"**Prodi Pilihan:** {p['prodi']} | **Jarak Pusat Kota:** {p['jarak_pusat_kota']} KM")
                    st.write(f"**Desil DTSEN:** {p['desil_dtsen']} | **KIP:** {p['no_kip']} | **KKS:** {p['no_kks']}")

                    catatan = st.text_input("Catatan Verifikasi Lapangan", "Berkas Valid Sesuai Lapangan", key=f"cat_{p['no_pendaftaran']}")
                    col_a, col_b = st.columns(2)
                    if col_a.button("Setujui & Verifikasi", key=f"acc_{p['no_pendaftaran']}"):
                        conn = get_db_connection()
                        conn.execute("""
                            UPDATE calon_pendaftar
                            SET status_verifikasi = 'Terverifikasi', catatan_operator = ?
                            WHERE no_pendaftaran = ?
                        """, (catatan, p['no_pendaftaran']))
                        conn.commit()
                        conn.close()
                        st.success("Pendaftar Berhasil Diverifikasi!")
                        st.rerun()
        else:
            st.info("Seluruh data calon pendaftar telah terverifikasi lapangan!")

    with tab2:
        st.subheader("Simulasi Ambang Batas Multi-Variabel")
        kuota = st.number_input("Masukkan Kuota Alokasi Penerima KIP", min_value=1, max_value=500, value=25)
        treshold_fuzzy = st.slider("Geser Ambang Batas Minimal Indeks Kelayakan Fuzzy", 0.0, 1.0, 0.55)

        conn = get_db_connection()
        query = """
            SELECT c.no_pendaftaran, c.nama_siswa, c.prodi, h.indeks_fuzzy, h.kategori_keputusan
            FROM calon_pendaftar c
            JOIN hasil_evaluasi_fdss h ON c.no_pendaftaran = h.no_pendaftaran
            WHERE h.flag_gugur = 0
            ORDER BY h.indeks_fuzzy DESC
        """
        df_eligible = pd.read_sql_query(query, conn)
        conn.close()

        if not df_eligible.empty:
            df_eligible['Lolos_Ambang_Batas'] = df_eligible['indeks_fuzzy'] >= treshold_fuzzy
            jumlah_lolos_total = df_eligible['Lolos_Ambang_Batas'].sum()
            st.write(f"Jumlah pelamar yang melampaui ambang batas kelayakan: **{jumlah_lolos_total}** orang.")

            # Ambil nominasi sebatas kuota
            df_lolos_kuota = df_eligible[df_eligible['Lolos_Ambang_Batas']].head(kuota).copy()
            df_lolos_kuota['Peringkat_Prodi'] = range(1, len(df_lolos_kuota) + 1)

            st.dataframe(df_lolos_kuota)

            if st.button("Simpan & Ekspor Nominasi ke Tabel Calon Penerima"):
                conn = get_db_connection()
                conn.execute("DELETE FROM calon_penerima")  # Refresh nominasi
                now_str = datetime.now().strftime("%Y-%m-%d")
                for _, r in df_lolos_kuota.iterrows():
                    conn.execute("""
                        INSERT OR REPLACE INTO calon_penerima (
                            no_pendaftaran, nama_siswa, prodi, indeks_fuzzy, peringkat_prodi, diverifikasi_oleh, tanggal_nominasi
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (r['no_pendaftaran'], r['nama_siswa'], r['prodi'], float(r['indeks_fuzzy']), int(r['Peringkat_Prodi']), st.session_state['username'], now_str))
                conn.commit()
                conn.close()
                st.success(f"Berhasil memindahkan {len(df_lolos_kuota)} pendaftar terbaik ke nominasi resmi!")


# 4. PORTAL ADMINISTRATOR
elif pilihan_portal.startswith("4"):
    st.markdown("<div class='portal-header'><h3>⚙️ Portal Administrator Utama (Sistem Pakar Kontrol)</h3></div>", unsafe_allow_html=True)

    cfg = load_config()

    tab_config, tab_eval, tab_sk = st.tabs(["🔧 Editor Visual Bobot Pakar", "🔄 Batch Re-Evaluation Engine", "📜 Penerbitan SK Final"])

    with tab_config:
        st.subheader("Ubah Skema Pembobotan Logika Fuzzy")
        c_sub1, c_sub2 = st.columns(2)
        with c_sub1:
            st.markdown("**1. Bobot Administratif & Prioritas Khusus:**")
            dtsen_b = st.number_input("Poin Hack Aktif DTSEN", value=cfg['bobot_khusus']['aktif_dtsen'])
            kip_b = st.number_input("Poin Kepemilikan KIP", value=cfg['bobot_khusus']['no_kip'])
            kks_b = st.number_input("Poin Kepemilikan KKS", value=cfg['bobot_khusus']['no_kks'])
            desil_1 = st.number_input("Poin Desil 1", value=cfg['bobot_khusus']['desil']['1'])
            desil_2 = st.number_input("Poin Desil 2", value=cfg['bobot_khusus']['desil']['2'])
        with c_sub2:
            st.markdown("**2. Bobot Kasta Kriteria Umum (Priority Rule Matrix):**")
            p1_b = st.number_input("Poin Kasta Utama (P1)", value=cfg['bobot_prioritas_umum']['P1'])
            p2_b = st.number_input("Poin Kasta Kedua (P2)", value=cfg['bobot_prioritas_umum']['P2'])
            p3_b = st.number_input("Poin Kasta Ketiga (P3)", value=cfg['bobot_prioritas_umum']['P3'])
            p4_b = st.number_input("Poin Kasta Keempat (P4)", value=cfg['bobot_prioritas_umum']['P4'])
            p5_b = st.number_input("Poin Kasta Kelima (P5)", value=cfg['bobot_prioritas_umum']['P5'])

        if st.button("Terapkan & Backup Otomatis Konfigurasi Pakar"):
            cfg['bobot_khusus']['aktif_dtsen'] = dtsen_b
            cfg['bobot_khusus']['no_kip'] = kip_b
            cfg['bobot_khusus']['no_kks'] = kks_b
            cfg['bobot_khusus']['desil']['1'] = desil_1
            cfg['bobot_khusus']['desil']['2'] = desil_2

            cfg['bobot_prioritas_umum']['P1'] = p1_b
            cfg['bobot_prioritas_umum']['P2'] = p2_b
            cfg['bobot_prioritas_umum']['P3'] = p3_b
            cfg['bobot_prioritas_umum']['P4'] = p4_b
            cfg['bobot_prioritas_umum']['P5'] = p5_b

            save_config(cfg)
            st.success("Konfigurasi baru berhasil diterapkan secara global & dicadangkan secara otomatis!")

    with tab_eval:
        st.write("Gunakan tombol di bawah ini untuk memicu kalkulasi ulang massal (*Batch Re-Evaluation*) terhadap seluruh data pendaftar menggunakan parameter aturan terbaru yang baru Anda simpan.")
        if st.button("Mulai Batch Re-Evaluation (Sistem Pakar)"):
            conn = get_db_connection()
            pendaftar_all = conn.execute("SELECT * FROM calon_pendaftar").fetchall()

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            for p in pendaftar_all:
                p_row = {
                    'Aktif DTSEN': p['aktif_dtsen'], 'Desil DTSEN': p['desil_dtsen'],
                    'No. KIP': p['no_kip'], 'No. KKS': p['no_kks'],
                    'Pekerjaan Ayah': p['pekerjaan_ayah'], 'Pekerjaan Ibu': p['pekerjaan_ibu'],
                    'Penghasilan Ayah': p['penghasilan_ayah'], 'Penghasilan Ibu': p['penghasilan_ibu'],
                    'Kepemilikan Rumah': p['kepemilikan_rumah'], 'Sumber Listrik': p['sumber_listrik'],
                    'Luas Tanah': p['luas_tanah'], 'Luas Bangunan': p['luas_bangunan'],
                    'Sumber Air': p['sumber_air'], 'MCK': p['mck'],
                    'Prestasi Siswa': p['prestasi_siswa'], 'Jumlah Tanggungan': p['jumlah_tanggungan'],
                    'Jarak Pusat Kota (KM)': p['jarak_pusat_kota']
                }
                eval_res = hitung_fdss_sejati(p_row, cfg)
                conn.execute("""
                    UPDATE hasil_evaluasi_fdss
                    SET skor_pakar = ?, indeks_fuzzy = ?, kategori_keputusan = ?, flag_gugur = ?, keterangan = ?, rincian_json = ?, evaluated_at = ?
                    WHERE no_pendaftaran = ?
                """, (
                    float(eval_res['Skor_Pakar']), float(eval_res['Indeks_Fuzzy']),
                    eval_res['Kategori_FDSS'], int(eval_res['Flag_Gugur']),
                    eval_res['Keterangan_Pakar'], eval_res['Rincian_JSON'], now_str, p['no_pendaftaran']
                ))
            conn.commit()
            conn.close()
            st.success("Evaluasi Ulang Seluruh Pelamar Berhasil Dilakukan!")

    with tab_sk:
        st.subheader("Penetapan Surat Keputusan (SK) Final")
        no_sk = st.text_input("Nomor Surat Keputusan Resmi (SK)", "SK-REKTOR/KIP/2026/001")

        conn = get_db_connection()
        nominasi_all = conn.execute("""
            SELECT cp.no_pendaftaran, cp.nama_siswa, cp.prodi, cp.indeks_fuzzy, cd.asal_sekolah
            FROM calon_penerima cp
            JOIN calon_pendaftar cd ON cp.no_pendaftaran = cd.no_pendaftaran
        """).fetchall()
        conn.close()

        if nominasi_all:
            st.write(f"Ditemukan **{len(nominasi_all)}** calon mahasiswa dalam daftar nominasi aktif:")

            df_nominasi = pd.DataFrame([dict(x) for x in nominasi_all])
            st.dataframe(df_nominasi)

            if st.button("Sahkan & Terbitkan SK Penetapan Final"):
                conn = get_db_connection()
                tgl = datetime.now().strftime("%Y-%m-%d")
                for n in nominasi_all:
                    conn.execute("""
                        INSERT OR REPLACE INTO penetapan_final (
                            nomor_sk, no_pendaftaran, nama_siswa, asal_sekolah, prodi, indeks_fuzzy, ditetapkan_oleh, tanggal_penetapan
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (no_sk, n['no_pendaftaran'], n['nama_siswa'], n['asal_sekolah'], n['prodi'], float(n['indeks_fuzzy']), st.session_state['username'], tgl))
                conn.commit()
                conn.close()
                st.success("Penerbitan Surat Keputusan (SK) Final Berhasil Disahkan & Disimpan ke Database!")
        else:
            st.warning("Tidak ada nominasi aktif. Harap minta operator untuk memindahkan calon pendaftar di menu What-If terlebih dahulu.")
