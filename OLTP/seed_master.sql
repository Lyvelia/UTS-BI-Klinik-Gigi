INSERT INTO cabang (id_cabang, nama_cabang, kota, kabupaten_kota, latitude, longitude, pakai_reminder_otomatis) VALUES
('CB01', 'Senyum Banua Banjarmasin Tengah', 'Banjarmasin', 'Kota Banjarmasin', -3.31987, 114.59075, TRUE),
('CB02', 'Senyum Banua Banjarmasin Utara', 'Banjarmasin', 'Kota Banjarmasin', -3.31987, 114.59075, TRUE),
('CB03', 'Senyum Banua Banjarmasin Selatan', 'Banjarmasin', 'Kota Banjarmasin', -3.31987, 114.59075, TRUE),
('CB04', 'Senyum Banua Banjarbaru', 'Banjarbaru', 'Kota Banjarbaru', -3.4406, 114.8365, TRUE),
('CB05', 'Senyum Banua Martapura', 'Martapura', 'Kabupaten Banjar', -3.4109, 114.8642, FALSE),
('CB06', 'Senyum Banua Pelaihari', 'Pelaihari', 'Kabupaten Tanah Laut', -3.7987, 114.7788, TRUE),
('CB07', 'Senyum Banua Marabahan', 'Marabahan', 'Kabupaten Barito Kuala', -3.0136, 114.7687, FALSE),
('CB08', 'Senyum Banua Rantau', 'Rantau', 'Kabupaten Tapin', -2.9334, 115.1621, TRUE),
('CB09', 'Senyum Banua Kandangan', 'Kandangan', 'Kabupaten Hulu Sungai Selatan', -2.7837, 115.2772, TRUE),
('CB10', 'Senyum Banua Barabai', 'Barabai', 'Kabupaten Hulu Sungai Tengah', -2.58333, 115.38333, TRUE),
('CB11', 'Senyum Banua Amuntai', 'Amuntai', 'Kabupaten Hulu Sungai Utara', -2.41773, 115.24941, FALSE),
('CB12', 'Senyum Banua Paringin', 'Paringin', 'Kabupaten Balangan', -2.3357, 115.4749, FALSE),
('CB13', 'Senyum Banua Tanjung', 'Tanjung', 'Kabupaten Tabalong', -2.1709, 115.4077, TRUE),
('CB14', 'Senyum Banua Batulicin', 'Batulicin', 'Kabupaten Tanah Bumbu', -3.42022, 116.00611, TRUE),
('CB15', 'Senyum Banua Kotabaru', 'Kotabaru', 'Kabupaten Kotabaru', -3.24267, 116.22514, FALSE);

INSERT INTO tindakan (nama_tindakan, kategori, tarif, durasi_menit) VALUES
('Pemeriksaan dan Konsultasi', 'Preventif', 100000, 15),
('Scaling (Pembersihan Karang Gigi)', 'Preventif', 350000, 45),
('Tambal Gigi', 'Perawatan', 300000, 45),
('Perawatan Saluran Akar', 'Perawatan', 1200000, 60),
('Cabut Gigi', 'Bedah', 250000, 30),
('Operasi Gigi Bungsu', 'Bedah', 2500000, 90),
('Pasang Behel', 'Ortodonti', 6000000, 90),
('Kontrol Behel', 'Ortodonti', 200000, 30),
('Bleaching (Pemutihan Gigi)', 'Estetika', 1500000, 60),
('Gigi Tiruan Lepasan', 'Prostodonti', 1500000, 60);

INSERT INTO kanal_booking (nama_kanal) VALUES
('WhatsApp'),
('Aplikasi'),
('Telepon'),
('Datang Langsung');