CREATE TABLE cabang (
    id_cabang VARCHAR(4) PRIMARY KEY,
    nama_cabang VARCHAR(100) NOT NULL,
    kota VARCHAR(50) NOT NULL,
    kabupaten_kota VARCHAR(100) NOT NULL,
    latitude NUMERIC(9, 5) NOT NULL,
    longitude NUMERIC(9, 5) NOT NULL,
    pakai_reminder_otomatis BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE dokter (
    id_dokter SERIAL PRIMARY KEY,
    id_cabang VARCHAR(4) NOT NULL,
    nama_dokter VARCHAR(100) NOT NULL,
    jenis_kelamin CHAR(1) NOT NULL,
    spesialisasi VARCHAR(50) NOT NULL,

    FOREIGN KEY (id_cabang)
        REFERENCES cabang(id_cabang)
);

CREATE TABLE pasien (
    id_pasien SERIAL PRIMARY KEY,
    nama_pasien VARCHAR(100) NOT NULL,
    jenis_kelamin CHAR(1) NOT NULL,
    tgl_lahir DATE NOT NULL,
    no_hp VARCHAR(20),
    tgl_daftar DATE NOT NULL
);

CREATE TABLE tindakan (
    id_tindakan SERIAL PRIMARY KEY,
    nama_tindakan VARCHAR(100) NOT NULL,
    kategori VARCHAR(30) NOT NULL,
    tarif NUMERIC(12, 2) NOT NULL,
    durasi_menit INT NOT NULL
);

CREATE TABLE kanal_booking (
    id_kanal SERIAL PRIMARY KEY,
    nama_kanal VARCHAR(30) NOT NULL UNIQUE
);

CREATE TABLE janji_temu (
    id_janji SERIAL PRIMARY KEY,
    no_janji VARCHAR(20) NOT NULL UNIQUE,
    id_pasien INT NOT NULL,
    id_dokter INT NOT NULL,
    id_tindakan INT NOT NULL,
    id_kanal INT NOT NULL,
    waktu_booking TIMESTAMP NOT NULL,
    tgl_janji DATE NOT NULL,
    jam_janji TIME NOT NULL,
    status VARCHAR(20) NOT NULL,

    FOREIGN KEY (id_pasien)
        REFERENCES pasien(id_pasien),

    FOREIGN KEY (id_dokter)
        REFERENCES dokter(id_dokter),

    FOREIGN KEY (id_tindakan)
        REFERENCES tindakan(id_tindakan),

    FOREIGN KEY (id_kanal)
        REFERENCES kanal_booking(id_kanal)
);

CREATE TABLE pembayaran (
    id_pembayaran SERIAL PRIMARY KEY,
    id_janji INT NOT NULL UNIQUE,
    waktu_bayar TIMESTAMP NOT NULL,
    metode_bayar VARCHAR(20) NOT NULL,
    jumlah_bayar NUMERIC(12, 2) NOT NULL,

    FOREIGN KEY (id_janji)
        REFERENCES janji_temu(id_janji)
);