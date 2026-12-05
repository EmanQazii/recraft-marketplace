import 'package:flutter/foundation.dart';

import 'geo_pin.dart';

/// A city whose centre can stand in for a pin when the device location is not available.
@immutable
class KnownCity {
  const KnownCity(this.name, this.centre);

  final String name;
  final GeoPin centre;
}

/// Major Pakistani cities, alphabetical, with the coordinates of their centres.
const knownCities = [
  KnownCity('Bahawalpur', GeoPin(29.3956, 71.6836)),
  KnownCity('Faisalabad', GeoPin(31.4504, 73.1350)),
  KnownCity('Gujranwala', GeoPin(32.1877, 74.1945)),
  KnownCity('Hyderabad', GeoPin(25.3960, 68.3578)),
  KnownCity('Islamabad', GeoPin(33.6844, 73.0479)),
  KnownCity('Karachi', GeoPin(24.8607, 67.0011)),
  KnownCity('Lahore', GeoPin(31.5204, 74.3587)),
  KnownCity('Multan', GeoPin(30.1575, 71.5249)),
  KnownCity('Peshawar', GeoPin(34.0151, 71.5249)),
  KnownCity('Quetta', GeoPin(30.1798, 66.9750)),
  KnownCity('Rawalpindi', GeoPin(33.5651, 73.0169)),
  KnownCity('Sialkot', GeoPin(32.4945, 74.5229)),
];
