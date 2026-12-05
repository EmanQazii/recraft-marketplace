import 'package:flutter/foundation.dart';

/// A point on the map, as the backend's `Pin` (`{"lat": .., "lng": ..}`).
@immutable
class GeoPin {
  const GeoPin(this.lat, this.lng);

  static GeoPin? fromJson(Object? json) {
    if (json is! Map) return null;
    final lat = json['lat'];
    final lng = json['lng'];
    if (lat is! num || lng is! num) return null;
    return GeoPin(lat.toDouble(), lng.toDouble());
  }

  final double lat;
  final double lng;

  Map<String, double> toJson() => {'lat': lat, 'lng': lng};

  @override
  bool operator ==(Object other) => other is GeoPin && other.lat == lat && other.lng == lng;

  @override
  int get hashCode => Object.hash(lat, lng);
}
