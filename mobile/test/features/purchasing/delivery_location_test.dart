import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/location/geo_pin.dart';
import 'package:recraft/features/purchasing/application/delivery_location.dart';

void main() {
  group('nearestCity', () {
    test('a pin a few km from a city centre is labelled with that city', () {
      expect(nearestCity(const GeoPin(30.1665, 71.5249)).name, 'Multan');
      expect(nearestCity(const GeoPin(31.5204, 74.3587)).name, 'Lahore');
    });

    test('a city centre is its own nearest city', () {
      expect(nearestCity(const GeoPin(31.4504, 73.1350)).name, 'Faisalabad');
    });
  });
}
