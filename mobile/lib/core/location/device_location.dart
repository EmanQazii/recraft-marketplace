import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:geolocator/geolocator.dart';

import 'geo_pin.dart';

/// Why the current location could not be read, in words safe to show.
class LocationFailure implements Exception {
  const LocationFailure(this.message);

  final String message;

  @override
  String toString() => message;
}

/// Reads the phone's current position, asking for permission when needed.
class DeviceLocation {
  const DeviceLocation();

  Future<GeoPin> current() async {
    try {
      if (!await Geolocator.isLocationServiceEnabled()) {
        throw const LocationFailure('Turn on location services, or choose your city instead.');
      }
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied ||
          permission == LocationPermission.deniedForever) {
        throw const LocationFailure(
          'ReCraft may not use your location. Allow it in Settings, or choose your city.',
        );
      }
      final position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.high,
          timeLimit: Duration(seconds: 20),
        ),
      );
      return GeoPin(position.latitude, position.longitude);
    } on LocationFailure {
      rethrow;
    } catch (_) {
      throw const LocationFailure('We could not find your location. Choose your city instead.');
    }
  }
}

/// Overridden in tests.
final deviceLocationProvider = Provider<DeviceLocation>((ref) => const DeviceLocation());
