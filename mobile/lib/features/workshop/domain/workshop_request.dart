import '../../plan/domain/quote_request.dart';
import '../../plan/plan_strings.dart';

/// The Figma tabs on "Project Requests". The backend lists every request the craftsman was
/// invited to; the tab is decided by their own invitation.
enum InvitationFilter {
  fresh('New'),
  responded('Responded'),
  closed('Closed');

  const InvitationFilter(this.label);

  final String label;

  bool matches(QuoteRequest r) {
    final status = r.myInvitation?.status;
    return switch (this) {
      fresh => r.isOpen && status == 'requested',
      responded => r.isOpen && status == 'quoted',
      closed => !r.isOpen || !const {'requested', 'quoted'}.contains(status),
    };
  }
}

/// How the request reads on the craftsman's side.
extension WorkshopRequest on QuoteRequest {
  /// "80 × 48 × 36 cm" for a planned project, the custom sizes otherwise.
  String? get sizesLine {
    final p = plan;
    if (p != null) return PlanStrings.sizes(p.params);
    if (sizes.isEmpty) return null;
    return sizes.entries.map((e) => '${e.key.replaceAll('_', ' ')}: ${e.value}').join(' · ');
  }

  /// "Primary boards available · Support stock missing".
  String? get availability {
    final p = plan;
    if (p == null) return null;
    final found = {for (final s in p.sources) ...s.parts.map((x) => x.name)};
    final missing = {for (final m in p.missing) ...m.parts.map((x) => x.name)};
    final parts = [
      if (found.isNotEmpty) '${found.join(', ')} available',
      if (missing.isNotEmpty) '${missing.join(', ')} missing',
    ];
    return parts.isEmpty ? null : parts.join(' · ');
  }

  /// Who provides the material, said to the craftsman.
  String get materialsLine => switch (materialMode) {
    MaterialMode.buyerSupplies => 'The buyer provides them',
    MaterialMode.craftsmanSources => 'You arrange them',
    MaterialMode.mixed => 'A mix: agree it in your quote',
  };

  /// The badge on the card: what the craftsman's invitation says.
  String get invitationLabel => switch (myInvitation?.status) {
    null when isPublic && isOpen => 'Public job',
    'requested' when isOpen => 'New',
    'quoted' when isOpen => 'Quoted',
    'accepted' => 'Accepted',
    'declined' => 'Declined',
    _ => 'Closed',
  };
}
