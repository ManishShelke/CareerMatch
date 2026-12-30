"use client";

import React, { useState } from "react";
import { Mail, MessageSquare, CheckCircle2 } from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, Label, Textarea } from "@/components/ui/input";

export default function ContactPage() {
  const [submitted, setSubmitted] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !email.trim() || !message.trim()) return;
    setSubmitted(true);
  };

  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />
      <main className="flex-1 mx-auto max-w-3xl px-4 py-14 sm:px-6">
        <Badge variant="electric" className="mb-3">Support &amp; Feedback</Badge>
        <h1 className="font-[var(--font-display)] text-3xl sm:text-4xl font-extrabold text-[#15213D] mb-3">
          Contact CareerMatch AI
        </h1>
        <p className="text-[#747B8B] mb-8">
          Questions about supported ATS boards, self-hosting, privacy, or feature feedback? Reach out below.
        </p>

        <Card>
          {submitted ? (
            <div className="py-8 text-center space-y-3">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[#E8F5EF] text-[#16845B]">
                <CheckCircle2 className="h-6 w-6" />
              </div>
              <h2 className="font-[var(--font-display)] text-xl font-bold text-[#15213D]">
                Draft saved locally
              </h2>
              <p className="text-sm text-[#747B8B] max-w-md mx-auto">
                This self-hosted build does not forward contact forms to a third-party server. Configure SMTP or connect your support desk endpoint in production to receive submissions.
              </p>
              <Button variant="secondary" size="sm" onClick={() => setSubmitted(false)}>
                Send another note
              </Button>
            </div>
          ) : (
            <form onSubmit={onSubmit} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="c-name">Name</Label>
                  <Input id="c-name" required value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" />
                </div>
                <div>
                  <Label htmlFor="c-email">Email</Label>
                  <Input id="c-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" />
                </div>
              </div>
              <div>
                <Label htmlFor="c-msg">Message</Label>
                <Textarea id="c-msg" required value={message} onChange={(e) => setMessage(e.target.value)} placeholder="How can we help?" />
              </div>
              <Button type="submit">
                <MessageSquare className="h-4 w-4" />
                Send Message
              </Button>
            </form>
          )}
        </Card>

        <div className="mt-6 flex items-center gap-2 text-xs text-[#747B8B]">
          <Mail className="h-4 w-4 text-[#0047FF]" />
          <span>Self-hosted deployments configure `SMTP_FROM_EMAIL` in `.env` for password resets and notifications.</span>
        </div>
      </main>
      <Footer />
    </div>
  );
}
