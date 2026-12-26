import type { Metadata } from "next";
import { Suspense } from "react";

import { LoginForm } from "./login-form";

export const metadata: Metadata = { title: "Sign in" };

export default function LoginPage() {
  return (
    <div className="grid min-h-dvh lg:grid-cols-[1.1fr_1fr]">
      <section className="relative hidden overflow-hidden bg-sidebar p-12 text-sidebar-text lg:flex lg:flex-col lg:justify-between">
        <div className="flex items-center gap-2.5">
          <span className="grid size-9 place-items-center rounded-[10px] bg-primary font-display text-xl text-on-primary">R</span>
          <span className="font-display text-xl">ReCraft Admin</span>
        </div>
        <div className="max-w-md">
          <h1 className="font-display text-[44px] leading-[1.05] [font-stretch:125%]">Keep the marketplace trustworthy.</h1>
          <p className="mt-5 text-[17px] leading-relaxed text-sidebar-muted">
            Approve sellers and craftsmen, moderate listings and products, settle disputes and arrange transport, all in one place.
          </p>
        </div>
        <p className="text-xs text-sidebar-muted">Air University Multan · Final Year Project</p>
      </section>
      <section className="flex items-center justify-center px-5 py-12">
        <Suspense>
          <LoginForm />
        </Suspense>
      </section>
    </div>
  );
}
