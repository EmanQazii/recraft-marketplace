import 'package:flutter/foundation.dart';

import 'geo_pin.dart';

/// A city whose centre can stand in for a pin when the device location is not available.
@immutable
class KnownCity {
  const KnownCity(this.name, this.province, this.centre);

  final String name;
  final String province;
  final GeoPin centre;
}

/// The provinces and territories of Pakistan, each with its cities (alphabetical), and the
/// coordinates of each city centre. Used by the province → city pickers.
const pakistanProvinces = <String, List<KnownCity>>{
  'Punjab': [
    KnownCity('Arifwala', 'Punjab', GeoPin(30.2906, 73.0657)),
    KnownCity('Attock', 'Punjab', GeoPin(33.7660, 72.3609)),
    KnownCity('Bahawalnagar', 'Punjab', GeoPin(29.9987, 73.2536)),
    KnownCity('Bahawalpur', 'Punjab', GeoPin(29.3956, 71.6836)),
    KnownCity('Bhakkar', 'Punjab', GeoPin(31.6253, 71.0657)),
    KnownCity('Burewala', 'Punjab', GeoPin(30.1667, 72.6500)),
    KnownCity('Chakwal', 'Punjab', GeoPin(32.9328, 72.8630)),
    KnownCity('Chiniot', 'Punjab', GeoPin(31.7200, 72.9789)),
    KnownCity('Chishtian', 'Punjab', GeoPin(29.7967, 72.8578)),
    KnownCity('Daska', 'Punjab', GeoPin(32.3243, 74.3500)),
    KnownCity('Dera Ghazi Khan', 'Punjab', GeoPin(30.0561, 70.6348)),
    KnownCity('Faisalabad', 'Punjab', GeoPin(31.4504, 73.1350)),
    KnownCity('Gojra', 'Punjab', GeoPin(31.1487, 72.6866)),
    KnownCity('Gujranwala', 'Punjab', GeoPin(32.1877, 74.1945)),
    KnownCity('Gujrat', 'Punjab', GeoPin(32.5731, 74.0789)),
    KnownCity('Hafizabad', 'Punjab', GeoPin(32.0709, 73.6880)),
    KnownCity('Hasilpur', 'Punjab', GeoPin(29.6967, 72.5539)),
    KnownCity('Jampur', 'Punjab', GeoPin(29.6422, 70.5951)),
    KnownCity('Jaranwala', 'Punjab', GeoPin(31.3333, 73.4167)),
    KnownCity('Jhang', 'Punjab', GeoPin(31.2681, 72.3181)),
    KnownCity('Jhelum', 'Punjab', GeoPin(32.9425, 73.7257)),
    KnownCity('Kamoke', 'Punjab', GeoPin(31.9744, 74.2244)),
    KnownCity('Kasur', 'Punjab', GeoPin(31.1187, 74.4508)),
    KnownCity('Khanewal', 'Punjab', GeoPin(30.3017, 71.9321)),
    KnownCity('Khanpur', 'Punjab', GeoPin(28.6450, 70.6567)),
    KnownCity('Kharian', 'Punjab', GeoPin(32.8110, 73.8650)),
    KnownCity('Khushab', 'Punjab', GeoPin(32.2967, 72.3525)),
    KnownCity('Kot Addu', 'Punjab', GeoPin(30.4690, 70.9667)),
    KnownCity('Lahore', 'Punjab', GeoPin(31.5204, 74.3587)),
    KnownCity('Layyah', 'Punjab', GeoPin(30.9693, 70.9428)),
    KnownCity('Lodhran', 'Punjab', GeoPin(29.5339, 71.6324)),
    KnownCity('Mandi Bahauddin', 'Punjab', GeoPin(32.5861, 73.4917)),
    KnownCity('Mian Channu', 'Punjab', GeoPin(30.4400, 72.3500)),
    KnownCity('Mianwali', 'Punjab', GeoPin(32.5839, 71.5370)),
    KnownCity('Multan', 'Punjab', GeoPin(30.1575, 71.5249)),
    KnownCity('Murree', 'Punjab', GeoPin(33.9070, 73.3943)),
    KnownCity('Muzaffargarh', 'Punjab', GeoPin(30.0703, 71.1933)),
    KnownCity('Nankana Sahib', 'Punjab', GeoPin(31.4500, 73.7000)),
    KnownCity('Narowal', 'Punjab', GeoPin(32.1020, 74.8730)),
    KnownCity('Okara', 'Punjab', GeoPin(30.8138, 73.4534)),
    KnownCity('Pakpattan', 'Punjab', GeoPin(30.3436, 73.3897)),
    KnownCity('Pattoki', 'Punjab', GeoPin(31.0214, 73.8503)),
    KnownCity('Pind Dadan Khan', 'Punjab', GeoPin(32.5865, 73.0450)),
    KnownCity('Rahim Yar Khan', 'Punjab', GeoPin(28.4202, 70.2952)),
    KnownCity('Rajanpur', 'Punjab', GeoPin(29.1044, 70.3297)),
    KnownCity('Rawalpindi', 'Punjab', GeoPin(33.5651, 73.0169)),
    KnownCity('Sadiqabad', 'Punjab', GeoPin(28.3091, 70.1265)),
    KnownCity('Sahiwal', 'Punjab', GeoPin(30.6682, 73.1114)),
    KnownCity('Sargodha', 'Punjab', GeoPin(32.0836, 72.6711)),
    KnownCity('Sheikhupura', 'Punjab', GeoPin(31.7167, 73.9850)),
    KnownCity('Shujabad', 'Punjab', GeoPin(29.8803, 71.2950)),
    KnownCity('Sialkot', 'Punjab', GeoPin(32.4945, 74.5229)),
    KnownCity('Taxila', 'Punjab', GeoPin(33.7460, 72.8397)),
    KnownCity('Toba Tek Singh', 'Punjab', GeoPin(30.9709, 72.4826)),
    KnownCity('Vehari', 'Punjab', GeoPin(30.0452, 72.3489)),
    KnownCity('Wah Cantonment', 'Punjab', GeoPin(33.7715, 72.7510)),
  ],
  'Sindh': [
    KnownCity('Badin', 'Sindh', GeoPin(24.6560, 68.8370)),
    KnownCity('Dadu', 'Sindh', GeoPin(26.7319, 67.7750)),
    KnownCity('Ghotki', 'Sindh', GeoPin(28.0060, 69.3150)),
    KnownCity('Hyderabad', 'Sindh', GeoPin(25.3960, 68.3578)),
    KnownCity('Jacobabad', 'Sindh', GeoPin(28.2769, 68.4514)),
    KnownCity('Jamshoro', 'Sindh', GeoPin(25.4304, 68.2808)),
    KnownCity('Kandhkot', 'Sindh', GeoPin(28.2433, 69.1797)),
    KnownCity('Karachi', 'Sindh', GeoPin(24.8607, 67.0011)),
    KnownCity('Kashmore', 'Sindh', GeoPin(28.4326, 69.5836)),
    KnownCity('Khairpur', 'Sindh', GeoPin(27.5295, 68.7592)),
    KnownCity('Kotri', 'Sindh', GeoPin(25.3657, 68.3083)),
    KnownCity('Larkana', 'Sindh', GeoPin(27.5570, 68.2264)),
    KnownCity('Matiari', 'Sindh', GeoPin(25.5971, 68.4467)),
    KnownCity('Mirpur Khas', 'Sindh', GeoPin(25.5276, 69.0111)),
    KnownCity('Mithi', 'Sindh', GeoPin(24.7400, 69.8000)),
    KnownCity('Nawabshah', 'Sindh', GeoPin(26.2442, 68.4100)),
    KnownCity('Naushahro Feroze', 'Sindh', GeoPin(26.8401, 68.1227)),
    KnownCity('Sanghar', 'Sindh', GeoPin(26.0464, 68.9481)),
    KnownCity('Sehwan', 'Sindh', GeoPin(26.4243, 67.8613)),
    KnownCity('Shikarpur', 'Sindh', GeoPin(27.9556, 68.6382)),
    KnownCity('Sukkur', 'Sindh', GeoPin(27.7052, 68.8574)),
    KnownCity('Tando Adam', 'Sindh', GeoPin(25.7676, 68.6620)),
    KnownCity('Tando Allahyar', 'Sindh', GeoPin(25.4605, 68.7174)),
    KnownCity('Thatta', 'Sindh', GeoPin(24.7461, 67.9236)),
    KnownCity('Umerkot', 'Sindh', GeoPin(25.3616, 69.7361)),
  ],
  'Khyber Pakhtunkhwa': [
    KnownCity('Abbottabad', 'Khyber Pakhtunkhwa', GeoPin(34.1688, 73.2215)),
    KnownCity('Bannu', 'Khyber Pakhtunkhwa', GeoPin(32.9889, 70.6056)),
    KnownCity('Batkhela', 'Khyber Pakhtunkhwa', GeoPin(34.6178, 71.9708)),
    KnownCity('Charsadda', 'Khyber Pakhtunkhwa', GeoPin(34.1453, 71.7308)),
    KnownCity('Chitral', 'Khyber Pakhtunkhwa', GeoPin(35.8518, 71.7864)),
    KnownCity('Dera Ismail Khan', 'Khyber Pakhtunkhwa', GeoPin(31.8314, 70.9019)),
    KnownCity('Hangu', 'Khyber Pakhtunkhwa', GeoPin(33.5313, 71.0595)),
    KnownCity('Haripur', 'Khyber Pakhtunkhwa', GeoPin(33.9946, 72.9340)),
    KnownCity('Jamrud', 'Khyber Pakhtunkhwa', GeoPin(33.9997, 71.3790)),
    KnownCity('Karak', 'Khyber Pakhtunkhwa', GeoPin(33.1163, 71.0935)),
    KnownCity('Kohat', 'Khyber Pakhtunkhwa', GeoPin(33.5869, 71.4429)),
    KnownCity('Lakki Marwat', 'Khyber Pakhtunkhwa', GeoPin(32.6079, 70.9113)),
    KnownCity('Mansehra', 'Khyber Pakhtunkhwa', GeoPin(34.3300, 73.2000)),
    KnownCity('Mardan', 'Khyber Pakhtunkhwa', GeoPin(34.1989, 72.0404)),
    KnownCity('Mingora (Swat)', 'Khyber Pakhtunkhwa', GeoPin(34.7717, 72.3600)),
    KnownCity('Nowshera', 'Khyber Pakhtunkhwa', GeoPin(34.0153, 71.9747)),
    KnownCity('Peshawar', 'Khyber Pakhtunkhwa', GeoPin(34.0151, 71.5249)),
    KnownCity('Swabi', 'Khyber Pakhtunkhwa', GeoPin(34.1201, 72.4702)),
    KnownCity('Tank', 'Khyber Pakhtunkhwa', GeoPin(32.2167, 70.3833)),
    KnownCity('Timergara', 'Khyber Pakhtunkhwa', GeoPin(34.8281, 71.8408)),
  ],
  'Balochistan': [
    KnownCity('Chaman', 'Balochistan', GeoPin(30.9210, 66.4597)),
    KnownCity('Dera Murad Jamali', 'Balochistan', GeoPin(28.5466, 68.2231)),
    KnownCity('Gwadar', 'Balochistan', GeoPin(25.1264, 62.3225)),
    KnownCity('Hub', 'Balochistan', GeoPin(25.0500, 66.8833)),
    KnownCity('Kalat', 'Balochistan', GeoPin(29.0269, 66.5900)),
    KnownCity('Khuzdar', 'Balochistan', GeoPin(27.8000, 66.6167)),
    KnownCity('Loralai', 'Balochistan', GeoPin(30.3705, 68.5980)),
    KnownCity('Mastung', 'Balochistan', GeoPin(29.7997, 66.8455)),
    KnownCity('Nushki', 'Balochistan', GeoPin(29.5552, 66.0229)),
    KnownCity('Panjgur', 'Balochistan', GeoPin(26.9644, 64.0903)),
    KnownCity('Pishin', 'Balochistan', GeoPin(30.5810, 66.9965)),
    KnownCity('Quetta', 'Balochistan', GeoPin(30.1798, 66.9750)),
    KnownCity('Sibi', 'Balochistan', GeoPin(29.5430, 67.8773)),
    KnownCity('Turbat', 'Balochistan', GeoPin(26.0023, 63.0440)),
    KnownCity('Usta Muhammad', 'Balochistan', GeoPin(28.1781, 68.0436)),
    KnownCity('Zhob', 'Balochistan', GeoPin(31.3417, 69.4486)),
  ],
  'Islamabad Capital Territory': [
    KnownCity('Islamabad', 'Islamabad Capital Territory', GeoPin(33.6844, 73.0479)),
  ],
  'Gilgit-Baltistan': [
    KnownCity('Astore', 'Gilgit-Baltistan', GeoPin(35.3667, 74.8500)),
    KnownCity('Chilas', 'Gilgit-Baltistan', GeoPin(35.4206, 74.0944)),
    KnownCity('Gahkuch', 'Gilgit-Baltistan', GeoPin(36.1736, 73.7667)),
    KnownCity('Gilgit', 'Gilgit-Baltistan', GeoPin(35.9208, 74.3144)),
    KnownCity('Karimabad (Hunza)', 'Gilgit-Baltistan', GeoPin(36.3167, 74.6500)),
    KnownCity('Khaplu', 'Gilgit-Baltistan', GeoPin(35.1500, 76.3333)),
    KnownCity('Skardu', 'Gilgit-Baltistan', GeoPin(35.2971, 75.6333)),
  ],
  'Azad Jammu and Kashmir': [
    KnownCity('Athmuqam', 'Azad Jammu and Kashmir', GeoPin(34.5700, 73.9000)),
    KnownCity('Bagh', 'Azad Jammu and Kashmir', GeoPin(33.9811, 73.7761)),
    KnownCity('Bhimber', 'Azad Jammu and Kashmir', GeoPin(32.9744, 74.0786)),
    KnownCity('Hattian Bala', 'Azad Jammu and Kashmir', GeoPin(34.1690, 73.7430)),
    KnownCity('Kotli', 'Azad Jammu and Kashmir', GeoPin(33.5156, 73.9019)),
    KnownCity('Mirpur', 'Azad Jammu and Kashmir', GeoPin(33.1478, 73.7518)),
    KnownCity('Muzaffarabad', 'Azad Jammu and Kashmir', GeoPin(34.3700, 73.4711)),
    KnownCity('Pallandri', 'Azad Jammu and Kashmir', GeoPin(33.7150, 73.6860)),
    KnownCity('Rawalakot', 'Azad Jammu and Kashmir', GeoPin(33.8578, 73.7604)),
  ],
};

/// Every city, alphabetical.
final List<KnownCity> allCities = [
  for (final cities in pakistanProvinces.values) ...cities,
]..sort((a, b) => a.name.compareTo(b.name));

/// The known city with this name (case and spacing ignored), or null.
KnownCity? findCity(String name) {
  final key = name.trim().toLowerCase();
  if (key.isEmpty) return null;
  for (final c in allCities) {
    if (c.name.toLowerCase() == key) return c;
  }
  return null;
}
