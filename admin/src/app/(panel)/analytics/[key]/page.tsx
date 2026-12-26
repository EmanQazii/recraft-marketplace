"use client";

import { use } from "react";

import { ReportView } from "@/features/analytics/report-view";

export default function AnalyticsReportPage({ params }: { params: Promise<{ key: string }> }) {
  const { key } = use(params);
  return <ReportView reportKey={key} />;
}
