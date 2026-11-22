'use client';

import { useState } from 'react';
import { Mail, Instagram, Copy, Check, Send, AlertCircle, ArrowUpRight, ExternalLink } from 'lucide-react';

// ----------------------------------------------------------------------------
// Web3Forms Configuration:
// To receive form inquiries directly in your aeacord@gmail.com inbox:
// 1. Get a free access key at https://web3forms.com (takes 15 seconds)
// 2. Paste your access key below OR set NEXT_PUBLIC_WEB3FORMS_KEY in your environment
// If left empty or if connection fails, the form automatically falls back to
// opening the visitor's email client pre-filled with all inquiry details!
// ----------------------------------------------------------------------------
const WEB3FORMS_ACCESS_KEY = process.env.NEXT_PUBLIC_WEB3FORMS_KEY || '';
const DESTINATION_EMAIL = 'aeacord@gmail.com';

export default function Contact() {
  const [copied, setCopied] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    subject: 'Print Request',
    message: '',
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitStatus, setSubmitStatus] = useState(null); // { type: 'success' | 'mailto' | 'error', message: string, mailtoUrl?: string }

  const copyEmail = () => {
    navigator.clipboard.writeText(DESTINATION_EMAIL);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  // Helper to build pre-filled mailto URL
  const buildMailtoUrl = () => {
    const subjectLine = `[Fill The Frame] ${formData.subject} from ${formData.name || 'Collector'}`;
    const bodyContent =
      `Name: ${formData.name}\n` +
      `Email: ${formData.email}\n` +
      `Inquiry Type: ${formData.subject}\n\n` +
      `Message:\n${formData.message}\n\n` +
      `---\nSent via Fill The Frame Photography (https://fill-the-frame-photography.pages.dev)`;

    return `mailto:${DESTINATION_EMAIL}?subject=${encodeURIComponent(subjectLine)}&body=${encodeURIComponent(bodyContent)}`;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    setSubmitStatus(null);

    const accessKey = WEB3FORMS_ACCESS_KEY.trim();
    const mailtoUrl = buildMailtoUrl();

    // FALLBACK 1: If no Web3Forms access key is configured yet, open pre-filled email client
    if (!accessKey) {
      // Trigger user's mail client directly
      window.location.href = mailtoUrl;

      setSubmitStatus({
        type: 'mailto',
        message: 'Opening your email client with your message pre-filled. Please click send to deliver to aeacord@gmail.com!',
        mailtoUrl,
      });
      setIsSubmitting(false);
      return;
    }

    // DIRECT SUBMISSION via Web3Forms API
    try {
      const response = await fetch('https://api.web3forms.com/submit', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
        },
        body: JSON.stringify({
          access_key: accessKey,
          subject: `[Fill The Frame Portfolio] ${formData.subject} from ${formData.name}`,
          from_name: formData.name,
          replyto: formData.email,
          name: formData.name,
          email: formData.email,
          inquiry_type: formData.subject,
          message: formData.message,
          to_email: DESTINATION_EMAIL,
        }),
      });

      const result = await response.json();

      if (result.success) {
        setSubmitStatus({
          type: 'success',
          message: 'Thank you! Your inquiry has been delivered directly to aeacord@gmail.com. Andrew will respond shortly.',
        });
        setFormData({ name: '', email: '', subject: 'Print Request', message: '' });
      } else {
        // FALLBACK 2: If Web3Forms returns an error, open pre-filled mail client so inquiry is never lost
        window.location.href = mailtoUrl;
        setSubmitStatus({
          type: 'mailto',
          message: 'Could not send directly via form. We opened your email client with your message pre-filled to aeacord@gmail.com!',
          mailtoUrl,
        });
      }
    } catch (err) {
      console.error('Contact form delivery error:', err);
      // FALLBACK 3: On network exception, fall back to mailto client
      window.location.href = mailtoUrl;
      setSubmitStatus({
        type: 'mailto',
        message: 'Network issue. We opened your email app with your message pre-filled to aeacord@gmail.com!',
        mailtoUrl,
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <section id="contact" className="py-20 sm:py-24 bg-clay-bg dark:bg-espresso-bg border-t border-clay-border dark:border-espresso-border transition-colors duration-300">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="text-center max-w-2xl mx-auto mb-14">
          <div className="inline-flex items-center gap-2 text-clay-accent dark:text-espresso-accent text-xs tracking-widest uppercase font-semibold mb-2">
            <Mail className="w-3.5 h-3.5" />
            <span>Connect & Inquire</span>
          </div>
          <h2 className="font-display text-3xl sm:text-4xl md:text-5xl font-bold tracking-tight text-clay-text dark:text-espresso-text mb-4">
            Contact & Links
          </h2>
          <p className="text-sm sm:text-base text-clay-muted dark:text-espresso-muted font-light leading-relaxed">
            Direct communication for collector print requests, commercial commissions, and private photoshoot bookings.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 sm:gap-12 items-start">
          {/* Left Column: Direct Info Cards & Links */}
          <div className="lg:col-span-5 flex flex-col gap-6">
            {/* Direct Email Card with One-Click Copy */}
            <div className="p-6 sm:p-7 rounded-2xl bg-clay-card dark:bg-espresso-surface border border-clay-border dark:border-espresso-border shadow-xs">
              <span className="text-[11px] uppercase tracking-widest text-clay-muted dark:text-espresso-muted font-semibold block mb-2">
                Direct Email
              </span>

              <div className="flex items-center justify-between gap-3">
                <a
                  href={`mailto:${DESTINATION_EMAIL}`}
                  className="font-mono text-sm sm:text-base font-medium text-clay-text dark:text-espresso-text hover:text-clay-accent dark:hover:text-espresso-accent transition-colors truncate"
                >
                  {DESTINATION_EMAIL}
                </a>

                <button
                  onClick={copyEmail}
                  className="px-3 py-1.5 rounded-lg bg-clay-surface dark:bg-espresso-bg hover:bg-clay-border dark:hover:bg-espresso-border text-clay-text dark:text-espresso-text text-xs font-medium transition-all active:scale-95 flex items-center gap-1.5 shrink-0 border border-clay-border dark:border-espresso-border"
                  title="Copy email to clipboard"
                >
                  {copied ? (
                    <>
                      <Check className="w-3.5 h-3.5 text-clay-accent dark:text-espresso-accent" />
                      <span className="text-clay-accent dark:text-espresso-accent font-semibold">Copied!</span>
                    </>
                  ) : (
                    <>
                      <Copy className="w-3.5 h-3.5 text-clay-muted dark:text-espresso-muted" />
                      <span>Copy</span>
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* Instagram Link Card (Labeled @acordandrew) */}
            <div className="p-6 sm:p-7 rounded-2xl bg-clay-card dark:bg-espresso-surface border border-clay-border dark:border-espresso-border shadow-xs">
              <span className="text-[11px] uppercase tracking-widest text-clay-muted dark:text-espresso-muted font-semibold block mb-2">
                Field Dispatches & Social
              </span>

              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <Instagram className="w-5 h-5 text-clay-accent dark:text-espresso-accent shrink-0" />
                  <span className="font-semibold text-clay-text dark:text-espresso-text text-base">
                    @acordandrew
                  </span>
                </div>

                <a
                  href="https://instagram.com/acordandrew"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="px-4 py-1.5 rounded-lg bg-clay-accent/10 dark:bg-espresso-accent/15 hover:bg-clay-accent/20 dark:hover:bg-espresso-accent/25 text-clay-accent dark:text-espresso-accent border border-clay-accent/30 dark:border-espresso-accent/30 text-xs font-semibold transition-all flex items-center gap-1.5 active:scale-95"
                >
                  <span>Visit Instagram</span>
                  <ArrowUpRight className="w-3.5 h-3.5" />
                </a>
              </div>
            </div>
          </div>

          {/* Right Column: Inquiry Form */}
          <div className="lg:col-span-7">
            <form
              onSubmit={handleSubmit}
              className="p-8 sm:p-10 rounded-2xl bg-clay-card dark:bg-espresso-surface border border-clay-border dark:border-espresso-border shadow-xs flex flex-col gap-5"
            >
              <h3 className="font-display text-2xl font-bold text-clay-text dark:text-espresso-text">
                Send an Inquiry
              </h3>

              {/* Success Confirmation Feedback */}
              {submitStatus?.type === 'success' && (
                <div className="p-4 rounded-xl bg-clay-accent/15 dark:bg-espresso-accent/20 border border-clay-accent/30 dark:border-espresso-accent/30 text-clay-accent dark:text-espresso-accent text-xs flex items-center gap-3">
                  <Check className="w-4 h-4 shrink-0" />
                  <span>{submitStatus.message}</span>
                </div>
              )}

              {/* Mailto Pre-filled Fallback Feedback */}
              {submitStatus?.type === 'mailto' && (
                <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-700 dark:text-amber-300 text-xs flex flex-col gap-2">
                  <div className="flex items-center gap-2 font-medium">
                    <Mail className="w-4 h-4 shrink-0 text-amber-600 dark:text-amber-400" />
                    <span>{submitStatus.message}</span>
                  </div>
                  {submitStatus.mailtoUrl && (
                    <a
                      href={submitStatus.mailtoUrl}
                      className="inline-flex items-center gap-1 text-[11px] font-semibold underline hover:text-amber-900 dark:hover:text-amber-100 transition-colors"
                    >
                      <span>Click here if your email app didn't open automatically</span>
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </div>
              )}

              {/* Error Feedback */}
              {submitStatus?.type === 'error' && (
                <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-700 dark:text-rose-300 text-xs flex items-center gap-3">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>Unable to dispatch message directly. Please email {DESTINATION_EMAIL}.</span>
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
                <div>
                  <label className="block text-xs uppercase tracking-wider text-clay-muted dark:text-espresso-muted mb-2 font-medium">
                    Name *
                  </label>
                  <input
                    type="text"
                    name="name"
                    required
                    value={formData.name}
                    onChange={handleChange}
                    placeholder="Your Name"
                    className="w-full px-4 py-3 rounded-xl text-xs bg-clay-bg dark:bg-espresso-bg border border-clay-border dark:border-espresso-border text-clay-text dark:text-espresso-text placeholder-clay-muted/50 dark:placeholder-espresso-muted/50 focus:outline-none focus:border-clay-accent dark:focus:border-espresso-accent transition-colors"
                  />
                </div>

                <div>
                  <label className="block text-xs uppercase tracking-wider text-clay-muted dark:text-espresso-muted mb-2 font-medium">
                    Email *
                  </label>
                  <input
                    type="email"
                    name="email"
                    required
                    value={formData.email}
                    onChange={handleChange}
                    placeholder="name@example.com"
                    className="w-full px-4 py-3 rounded-xl text-xs bg-clay-bg dark:bg-espresso-bg border border-clay-border dark:border-espresso-border text-clay-text dark:text-espresso-text placeholder-clay-muted/50 dark:placeholder-espresso-muted/50 focus:outline-none focus:border-clay-accent dark:focus:border-espresso-accent transition-colors"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs uppercase tracking-wider text-clay-muted dark:text-espresso-muted mb-2 font-medium">
                  Subject *
                </label>
                <select
                  name="subject"
                  value={formData.subject}
                  onChange={handleChange}
                  className="w-full px-4 py-3 rounded-xl text-xs bg-clay-bg dark:bg-espresso-bg border border-clay-border dark:border-espresso-border text-clay-text dark:text-espresso-text focus:outline-none focus:border-clay-accent dark:focus:border-espresso-accent transition-colors"
                >
                  <option value="Print Request">Print Request</option>
                  <option value="Commission">Commission</option>
                  <option value="Photoshoot Booking">Photoshoot Booking</option>
                  <option value="General Inquiry">General Inquiry</option>
                </select>
              </div>

              <div>
                <label className="block text-xs uppercase tracking-wider text-clay-muted dark:text-espresso-muted mb-2 font-medium">
                  Message *
                </label>
                <textarea
                  name="message"
                  required
                  rows={4}
                  value={formData.message}
                  onChange={handleChange}
                  placeholder="Share details regarding print interest, project vision, or booking dates..."
                  className="w-full px-4 py-3 rounded-xl text-xs bg-clay-bg dark:bg-espresso-bg border border-clay-border dark:border-espresso-border text-clay-text dark:text-espresso-text placeholder-clay-muted/50 dark:placeholder-espresso-muted/50 focus:outline-none focus:border-clay-accent dark:focus:border-espresso-accent transition-colors resize-none"
                />
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="w-full mt-2 py-3.5 rounded-full bg-clay-accent hover:bg-clay-accentHover dark:bg-espresso-accent dark:hover:bg-espresso-accentHover disabled:opacity-60 text-white dark:text-espresso-bg font-semibold text-xs uppercase tracking-widest transition-all shadow-2xs active:scale-98 flex items-center justify-center gap-2"
              >
                {isSubmitting ? (
                  <span>Sending Message...</span>
                ) : (
                  <>
                    <span>Submit Inquiry</span>
                    <Send className="w-3.5 h-3.5" />
                  </>
                )}
              </button>
            </form>
          </div>
        </div>
      </div>
    </section>
  );
}
