import 'package:flutter/material.dart';

import '../../../core/widgets/feedback/status_badge.dart';
import '../../explore/domain/common.dart';

/// Where a commission job stands (backend `JOB_STATUS`), in the craftsman's words.
enum JobStatus {
  accepted('accepted', 'Accepted', StatusTone.positive, Icons.check_circle_outline_rounded),
  materialsPending(
    'materials_pending',
    'Waiting for materials',
    StatusTone.waiting,
    Icons.inventory_2_outlined,
  ),
  inProgress('in_progress', 'In progress', StatusTone.waiting, Icons.handyman_outlined),
  ready('ready', 'Ready', StatusTone.positive, Icons.inventory_outlined),
  completed('completed', 'Completed', StatusTone.positive, Icons.task_alt_rounded),
  cancelled('cancelled', 'Cancelled', StatusTone.neutral, Icons.block_outlined),
  disputed('disputed', 'In dispute', StatusTone.attention, Icons.report_gmailerrorred_rounded),
  settled('settled', 'Settled', StatusTone.neutral, Icons.handshake_outlined);

  const JobStatus(this.api, this.label, this.tone, this.icon);

  final String api;
  final String label;
  final StatusTone tone;
  final IconData icon;

  static JobStatus parse(String value) =>
      values.firstWhere((s) => s.api == value, orElse: () => accepted);

  String get explanation => switch (this) {
    accepted => 'The buyer chose your quote.',
    materialsPending => 'Waiting for the material orders to reach your workshop.',
    inProgress => 'Work is under way. Mark it ready when the piece is finished.',
    ready => 'The piece is ready. Complete the job once it is handed over and paid.',
    completed => 'The job is complete.',
    cancelled => 'The job was cancelled.',
    disputed => 'An admin is looking into a problem with this job.',
    settled => 'The dispute was settled.',
  };
}

/// The Figma tabs on "Active Jobs", as the statuses they ask the backend for.
enum JobFilter {
  all([]),
  inProgress(['accepted', 'materials_pending', 'in_progress', 'ready', 'disputed']),
  done(['completed', 'cancelled', 'settled']);

  const JobFilter(this.statuses);

  final List<String> statuses;
}

/// A payment the craftsman recorded (backend `JobPaymentOut`).
@immutable
class JobPayment {
  const JobPayment({required this.kind, required this.amount, required this.at, this.note});

  factory JobPayment.fromJson(Json json) => JobPayment(
    kind: json['kind'] as String,
    amount: json['amount'] as int,
    at: DateTime.parse(json['received_at'] as String),
    note: json['note'] as String?,
  );

  final String kind;
  final int amount;
  final DateTime at;
  final String? note;
}

@immutable
class JobEvent {
  const JobEvent({required this.status, required this.at, this.note});

  factory JobEvent.fromJson(Json json) => JobEvent(
    status: JobStatus.parse(json['to_status'] as String),
    at: DateTime.parse(json['created_at'] as String),
    note: json['note'] as String?,
  );

  final JobStatus status;
  final DateTime at;
  final String? note;
}

/// A commission job (backend `JobOut`).
@immutable
class Job {
  const Job({
    required this.id,
    required this.requestId,
    required this.title,
    required this.status,
    required this.agreedTotal,
    required this.labourFee,
    required this.materialEstimate,
    required this.deliveryFee,
    required this.timelineDays,
    required this.delivers,
    required this.customerName,
    required this.paidTotal,
    required this.createdAt,
    this.customerPhone,
    this.agreedDate,
    this.payments = const [],
    this.history = const [],
    this.actions = const [],
  });

  factory Job.fromJson(Json json) {
    final customer = json['customer'] as Json;
    return Job(
      id: json['id'] as int,
      requestId: json['request_id'] as int,
      title: json['title'] as String,
      status: JobStatus.parse(json['status'] as String),
      agreedTotal: json['agreed_total'] as int,
      labourFee: json['labour_fee'] as int,
      materialEstimate: json['material_estimate'] as int,
      deliveryFee: json['delivery_fee'] as int,
      timelineDays: json['timeline_days'] as int,
      delivers: json['leg2_method'] == 'craftsman_delivery',
      customerName: customer['name'] as String,
      customerPhone: customer['phone'] as String?,
      paidTotal: json['paid_total'] as int? ?? 0,
      agreedDate: DateTime.tryParse(json['agreed_date'] as String? ?? ''),
      payments: [
        for (final p in json['payments'] as List? ?? const []) JobPayment.fromJson(p as Json),
      ],
      history: [for (final h in json['history'] as List? ?? const []) JobEvent.fromJson(h as Json)],
      actions: List<String>.from(json['actions'] as List? ?? const []),
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  final int id;
  final int requestId;
  final String title;
  final JobStatus status;
  final int agreedTotal;
  final int labourFee;
  final int materialEstimate;
  final int deliveryFee;
  final int timelineDays;

  /// The craftsman delivers the piece; otherwise the buyer collects it.
  final bool delivers;
  final String customerName;
  final String? customerPhone;
  final int paidTotal;
  final DateTime? agreedDate;
  final List<JobPayment> payments;
  final List<JobEvent> history;

  /// What the craftsman may do now: ready, complete, cancel, record_payment, ...
  final List<String> actions;
  final DateTime createdAt;

  bool can(String action) => actions.contains(action);

  int get owed => (agreedTotal - paidTotal).clamp(0, agreedTotal);
}
