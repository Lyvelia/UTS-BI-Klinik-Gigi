CREATE SCHEMA dw;

CREATE TABLE dw.dim_waktu (
    waktu_key INT PRIMARY KEY,
    tanggal DATE NOT NULL UNIQUE,
    hari INT NOT NULL,
    nama_hari VARCHAR(10) NOT NULL,
    minggu_ke INT NOT NULL,
    bulan INT NOT NULL,
    nama_bulan VARCHAR(10) NOT NULL,
    kuartal INT NOT NULL,
    tahun INT NOT NULL,
    is_akhir_pekan BOOLEAN NOT NULL,
    musim VARCHAR(10) NOT NULL,
    is_libur BOOLEAN NOT NULL,
    jenis_libur VARCHAR(20),
    nama_libur VARCHAR(100),
    is_sekitar_libur BOOLEAN NOT NULL
);

CREATE TABLE dw.dim_jam (
    jam_key INT PRIMARY KEY,
    jam TIME NOT NULL UNIQUE,
    sesi VARCHAR(10) NOT NULL
);

CREATE TABLE dw.dim_cabang (
    cabang_key SERIAL PRIMARY KEY,
    id_cabang VARCHAR(4) NOT NULL UNIQUE,
    nama_cabang VARCHAR(100) NOT NULL,
    kota VARCHAR(50) NOT NULL,
    kabupaten_kota VARCHAR(100) NOT NULL,
    pakai_reminder_otomatis BOOLEAN NOT NULL
);

CREATE TABLE dw.dim_dokter (
    dokter_key SERIAL PRIMARY KEY,
    id_dokter INT NOT NULL UNIQUE,
    nama_dokter VARCHAR(100) NOT NULL,
    jenis_kelamin VARCHAR(10) NOT NULL,
    spesialisasi VARCHAR(50) NOT NULL
);

CREATE TABLE dw.dim_pasien (
    pasien_key SERIAL PRIMARY KEY,
    id_pasien INT NOT NULL UNIQUE,
    jenis_kelamin VARCHAR(10) NOT NULL,
    kelompok_umur VARCHAR(20) NOT NULL,
    tahun_daftar INT NOT NULL,
    punya_no_hp BOOLEAN NOT NULL
);

CREATE TABLE dw.dim_tindakan (
    tindakan_key SERIAL PRIMARY KEY,
    id_tindakan INT NOT NULL UNIQUE,
    nama_tindakan VARCHAR(100) NOT NULL,
    kategori VARCHAR(30) NOT NULL,
    tarif NUMERIC(12, 2) NOT NULL,
    durasi_menit INT NOT NULL
);

CREATE TABLE dw.dim_kanal (
    kanal_key SERIAL PRIMARY KEY,
    id_kanal INT NOT NULL UNIQUE,
    nama_kanal VARCHAR(30) NOT NULL
);

CREATE TABLE dw.dim_cuaca (
    cuaca_key SERIAL PRIMARY KEY,
    tanggal DATE NOT NULL,
    kota VARCHAR(50) NOT NULL,
    curah_hujan_mm NUMERIC(6, 1),
    kategori_hujan VARCHAR(20) NOT NULL,

    UNIQUE (tanggal, kota)
);

CREATE TABLE dw.fact_janji_temu (
    janji_temu_key BIGSERIAL PRIMARY KEY,
    no_janji VARCHAR(20) NOT NULL UNIQUE,
    tgl_booking_key INT NOT NULL,
    tgl_janji_key INT NOT NULL,
    jam_key INT NOT NULL,
    cabang_key INT NOT NULL,
    dokter_key INT NOT NULL,
    pasien_key INT NOT NULL,
    tindakan_key INT NOT NULL,
    kanal_key INT NOT NULL,
    cuaca_key INT NOT NULL,
    status VARCHAR(10) NOT NULL,
    is_no_show SMALLINT NOT NULL,
    dapat_reminder BOOLEAN NOT NULL,
    status_reminder VARCHAR(20) NOT NULL,
    lead_time_hari INT NOT NULL,
    tarif_rp NUMERIC(12, 2) NOT NULL,
    lost_revenue_rp NUMERIC(12, 2) NOT NULL,
    waktu_load TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (tgl_booking_key)
        REFERENCES dw.dim_waktu(waktu_key),

    FOREIGN KEY (tgl_janji_key)
        REFERENCES dw.dim_waktu(waktu_key),

    FOREIGN KEY (jam_key)
        REFERENCES dw.dim_jam(jam_key),

    FOREIGN KEY (cabang_key)
        REFERENCES dw.dim_cabang(cabang_key),

    FOREIGN KEY (dokter_key)
        REFERENCES dw.dim_dokter(dokter_key),

    FOREIGN KEY (pasien_key)
        REFERENCES dw.dim_pasien(pasien_key),

    FOREIGN KEY (tindakan_key)
        REFERENCES dw.dim_tindakan(tindakan_key),

    FOREIGN KEY (kanal_key)
        REFERENCES dw.dim_kanal(kanal_key),

    FOREIGN KEY (cuaca_key)
        REFERENCES dw.dim_cuaca(cuaca_key)
);

CREATE INDEX idx_fact_tgl_janji ON dw.fact_janji_temu (tgl_janji_key);
CREATE INDEX idx_fact_cabang ON dw.fact_janji_temu (cabang_key);
CREATE INDEX idx_fact_dokter ON dw.fact_janji_temu (dokter_key);
CREATE INDEX idx_fact_pasien ON dw.fact_janji_temu (pasien_key);
CREATE INDEX idx_fact_tindakan ON dw.fact_janji_temu (tindakan_key);
CREATE INDEX idx_fact_kanal ON dw.fact_janji_temu (kanal_key);
CREATE INDEX idx_fact_cuaca ON dw.fact_janji_temu (cuaca_key);

CREATE TABLE dw.etl_log (
    id_log SERIAL PRIMARY KEY,
    waktu_mulai TIMESTAMP NOT NULL,
    waktu_selesai TIMESTAMP,
    jenis_load VARCHAR(20) NOT NULL,
    baris_fact_baru INT,
    status VARCHAR(20) NOT NULL,
    keterangan TEXT
);