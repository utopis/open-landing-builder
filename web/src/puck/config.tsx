import type { Config } from '@puckeditor/core';

export interface BrandTokens {
  accentColor: string;
  backgroundColor: string;
  textColor: string;
}

export function createPuckConfig(tokens: BrandTokens): Config {
  const accent = tokens.accentColor || '#d97706';

  return {
    categories: {
      conversion: {
        title: 'DTC Conversion Blocks',
        components: ['Hero', 'OfferBox', 'StickyCTA', 'QuizToOffer', 'Guarantee'],
      },
      storyProof: {
        title: 'Editorial & Proof Blocks',
        components: ['FounderStory', 'ListicleItem', 'BeforeAfter', 'ReviewWall', 'ComparisonChart', 'UGCVideoEmbed', 'FAQ'],
      },
    },
    components: {
      Hero: {
        label: 'Hero Section',
        fields: {
          eyebrow: { type: 'text', label: 'Eyebrow Badge' },
          headline: { type: 'textarea', label: 'Headline' },
          subheadline: { type: 'textarea', label: 'Subheadline' },
          socialProof: { type: 'text', label: 'Social Proof Line' },
          ctaLabel: { type: 'text', label: 'CTA Button Text' },
          ctaUrl: { type: 'text', label: 'Shopify Destination URL' },
          microCopy: { type: 'text', label: 'Micro-copy under CTA' },
        },
        defaultProps: {
          eyebrow: 'EDITORIAL SPECIAL REPORT',
          headline: '7 Reasons 48,000+ Women Switched to Waterproof 18k PVD Gold',
          subheadline: 'Shower, swim, and sweat daily with zero tarnish and zero green skin.',
          socialProof: '4.9/5 from 14,200+ verified buyers',
          ctaLabel: 'Claim Your Waterproof Stack →',
          ctaUrl: 'https://aurelia-shine.myshopify.com/collections/waterproof-stacks',
          microCopy: '60-Day Swim Guarantee · Free Express Shipping',
        },
        render: ({ eyebrow, headline, subheadline, socialProof, ctaLabel, microCopy }) => (
          <section className="px-6 py-12 text-center bg-[#faf8f5] text-zinc-900">
            <div className="max-w-3xl mx-auto">
              <span
                className="inline-block text-[11px] font-bold tracking-wider uppercase px-3 py-1 rounded-full mb-4"
                style={{ backgroundColor: `${accent}20`, color: accent }}
              >
                {eyebrow}
              </span>
              <h1 className="text-3xl md:text-5xl font-extrabold tracking-tight leading-tight mb-4">{headline}</h1>
              <p className="text-base md:text-lg text-zinc-600 max-w-2xl mx-auto mb-5">{subheadline}</p>
              <div className="inline-flex items-center gap-2 text-sm text-zinc-700 mb-6">
                <span className="text-amber-500 tracking-widest">★★★★★</span>
                <span>{socialProof}</span>
              </div>
              <div className="flex flex-col items-center gap-2">
                <span
                  className="inline-block px-7 py-3.5 rounded-xl font-bold text-white shadow-md"
                  style={{ backgroundColor: accent }}
                >
                  {ctaLabel}
                </span>
                <span className="text-xs text-zinc-500">{microCopy}</span>
              </div>
            </div>
          </section>
        ),
      },

      FounderStory: {
        label: 'Founder Story',
        fields: {
          founderName: { type: 'text', label: 'Founder Name' },
          founderTitle: { type: 'text', label: 'Title / Credentials' },
          heading: { type: 'text', label: 'Story Headline' },
          story: { type: 'textarea', label: 'Narrative Copy' },
          pullQuote: { type: 'textarea', label: 'Pull Quote' },
        },
        defaultProps: {
          founderName: 'Elena Vance',
          founderTitle: 'Founder · Former Watch Coating Engineer',
          heading: 'Why We Brought Dive-Watch PVD Metallurgy to Everyday Jewelry',
          story: 'After spending $1,400 on vermeil jewelry that tarnished in weeks, we fused real 18k gold onto surgical 316L steel inside a vacuum chamber.',
          pullQuote: 'Sweat, chlorine, and saltwater simply cannot penetrate vacuum-bonded PVD.',
        },
        render: ({ founderName, founderTitle, heading, story, pullQuote }) => (
          <section className="px-6 py-8 bg-[#faf8f5] text-zinc-900">
            <div className="max-w-3xl mx-auto bg-white border border-zinc-200 rounded-2xl p-6 shadow-sm">
              <div className="flex items-center gap-3 mb-4">
                <div
                  className="w-11 h-11 rounded-full flex items-center justify-center font-bold text-white"
                  style={{ backgroundColor: accent }}
                >
                  {String(founderName || 'E').charAt(0)}
                </div>
                <div>
                  <div className="font-bold text-sm">{founderName}</div>
                  <div className="text-xs text-zinc-500">{founderTitle}</div>
                </div>
              </div>
              <h2 className="text-xl font-bold mb-2">{heading}</h2>
              <p className="text-sm text-zinc-600 leading-relaxed mb-4">{story}</p>
              <blockquote
                className="text-sm italic text-zinc-800 px-4 py-3 rounded-r-lg bg-amber-50 border-l-4"
                style={{ borderColor: accent }}
              >
                “{pullQuote}”
              </blockquote>
            </div>
          </section>
        ),
      },

      ListicleItem: {
        label: 'Listicle Item ("7 Reasons")',
        fields: {
          number: { type: 'text', label: 'Reason Number (01–07)' },
          statBadge: { type: 'text', label: 'Proof Pill' },
          headline: { type: 'text', label: 'Reason Headline' },
          body: { type: 'textarea', label: 'Explanation' },
          ctaLabel: { type: 'text', label: 'Inline CTA Text (optional)' },
          ctaUrl: { type: 'text', label: 'Shopify URL' },
        },
        defaultProps: {
          number: '01',
          statBadge: '10x Thicker Bonding',
          headline: 'Vacuum PVD Coating Never Peels in the Shower or Ocean',
          body: 'Physical Vapor Deposition bonds real 18k gold onto 316L stainless steel at the molecular level.',
          ctaLabel: 'See the 30-day saltwater lab test',
          ctaUrl: 'https://aurelia-shine.myshopify.com/collections/waterproof-stacks',
        },
        render: ({ number, statBadge, headline, body, ctaLabel }) => (
          <section className="px-6 py-4 bg-[#faf8f5] text-zinc-900">
            <div className="max-w-3xl mx-auto bg-white border border-zinc-200 rounded-2xl p-6 flex gap-5">
              <div className="text-3xl font-extrabold leading-none" style={{ color: accent }}>
                {number}
              </div>
              <div>
                <span className="inline-block text-[11px] font-bold bg-zinc-100 text-zinc-800 px-2.5 py-0.5 rounded-full mb-2">
                  {statBadge}
                </span>
                <h3 className="text-lg font-bold mb-1.5">{headline}</h3>
                <p className="text-sm text-zinc-600 leading-relaxed mb-2">{body}</p>
                {ctaLabel && (
                  <span className="text-sm font-bold" style={{ color: accent }}>
                    {ctaLabel} →
                  </span>
                )}
              </div>
            </div>
          </section>
        ),
      },

      BeforeAfter: {
        label: 'Before / After Split',
        fields: {
          timeframe: { type: 'text', label: 'Timeframe Badge' },
          heading: { type: 'text', label: 'Section Heading' },
          beforeTitle: { type: 'text', label: 'Before Column Title' },
          beforePoints: { type: 'textarea', label: 'Before Bullets (1 per line)' },
          afterTitle: { type: 'text', label: 'After Column Title' },
          afterPoints: { type: 'textarea', label: 'After Bullets (1 per line)' },
        },
        defaultProps: {
          timeframe: 'After 90 Days of Daily Wear',
          heading: 'Why Ordinary Gold Vermeil Fails',
          beforeTitle: 'Ordinary Gold-Plated ($150)',
          beforePoints: 'Fades after 3 weeks\nTurns skin green\nRemove before every shower',
          afterTitle: 'Aurelia 18k PVD ($48)',
          afterPoints: 'Identical luster after 365+ showers\nHypoallergenic 316L steel\nLifetime color warranty',
        },
        render: ({ timeframe, heading, beforeTitle, beforePoints, afterTitle, afterPoints }) => (
          <section className="px-6 py-8 bg-[#faf8f5] text-zinc-900">
            <div className="max-w-3xl mx-auto">
              <div className="text-center mb-5">
                <span
                  className="inline-block text-[11px] font-bold uppercase px-3 py-1 rounded-full mb-2"
                  style={{ backgroundColor: `${accent}20`, color: accent }}
                >
                  {timeframe}
                </span>
                <h2 className="text-2xl font-bold">{heading}</h2>
              </div>
              <div className="grid md:grid-cols-2 gap-4">
                <div className="bg-red-50 border border-red-200 rounded-xl p-5">
                  <h3 className="font-bold text-red-900 mb-3">{beforeTitle}</h3>
                  <ul className="space-y-2 text-sm text-red-900/80">
                    {String(beforePoints || '')
                      .split('\n')
                      .filter(Boolean)
                      .map((p, i) => (
                        <li key={i}>✕ {p}</li>
                      ))}
                  </ul>
                </div>
                <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-5">
                  <h3 className="font-bold text-emerald-900 mb-3">{afterTitle}</h3>
                  <ul className="space-y-2 text-sm text-emerald-900/80">
                    {String(afterPoints || '')
                      .split('\n')
                      .filter(Boolean)
                      .map((p, i) => (
                        <li key={i}>✓ {p}</li>
                      ))}
                  </ul>
                </div>
              </div>
            </div>
          </section>
        ),
      },

      ReviewWall: {
        label: 'Verified Review Wall',
        fields: {
          heading: { type: 'text', label: 'Section Heading' },
          reviews: {
            type: 'array',
            label: 'Customer Reviews',
            arrayFields: {
              headline: { type: 'text', label: 'Title' },
              quote: { type: 'textarea', label: 'Review Quote' },
              author: { type: 'text', label: 'Reviewer Name' },
            },
          },
        },
        defaultProps: {
          heading: '48,000+ Daily Wearers Never Take It Off',
          reviews: [
            { headline: "Haven't taken it off in 6 months", quote: 'Ocean, hot yoga, showers — still looks brand new.', author: 'Hannah R.' },
            { headline: 'Zero ear irritation', quote: 'Finally hoops I can sleep in comfortably.', author: 'Lauren M.' },
            { headline: 'Matches my solid 14k gold', quote: 'Warm tone, not brassy at all.', author: 'Priya K.' },
          ],
        },
        render: ({ heading, reviews }) => (
          <section className="px-6 py-8 bg-[#faf8f5] text-zinc-900">
            <div className="max-w-3xl mx-auto">
              <h2 className="text-2xl font-bold text-center mb-5">{heading}</h2>
              <div className="grid md:grid-cols-3 gap-4">
                {(Array.isArray(reviews) ? reviews : []).map((r: { headline?: string; quote?: string; author?: string }, i: number) => (
                  <div key={i} className="bg-white border border-zinc-200 rounded-xl p-4 shadow-sm">
                    <div className="text-amber-500 text-xs mb-1.5">★★★★★</div>
                    <div className="font-bold text-sm mb-1">{r.headline}</div>
                    <p className="text-xs text-zinc-600 leading-relaxed mb-3">{r.quote}</p>
                    <div className="text-[11px] text-zinc-500 font-medium">{r.author} · Verified</div>
                  </div>
                ))}
              </div>
            </div>
          </section>
        ),
      },

      ComparisonChart: {
        label: 'Us vs. Them Comparison',
        fields: {
          heading: { type: 'text', label: 'Heading' },
          ourBrand: { type: 'text', label: 'Our Brand Column' },
          competitorBrand: { type: 'text', label: 'Competitor Column' },
          rows: {
            type: 'array',
            label: 'Comparison Rows',
            arrayFields: {
              feature: { type: 'text', label: 'Feature' },
              ours: { type: 'text', label: 'Our Value' },
              theirs: { type: 'text', label: 'Competitor Value' },
            },
          },
        },
        defaultProps: {
          heading: 'How We Compare',
          ourBrand: 'Aurelia 18k PVD',
          competitorBrand: 'Traditional Vermeil',
          rows: [
            { feature: 'Shower & Ocean Proof', ours: '✓ Yes', theirs: '✕ Remove before water' },
            { feature: 'Hypoallergenic Core', ours: '✓ 316L Steel', theirs: 'Brass / Silver' },
            { feature: 'Chain Price', ours: '✓ $48', theirs: '$148 – $240' },
          ],
        },
        render: ({ heading, ourBrand, competitorBrand, rows }) => (
          <section className="px-6 py-8 bg-[#faf8f5] text-zinc-900">
            <div className="max-w-3xl mx-auto">
              <h2 className="text-2xl font-bold text-center mb-5">{heading}</h2>
              <div className="bg-white border border-zinc-200 rounded-xl overflow-hidden">
                <table className="w-full text-sm text-left">
                  <thead className="bg-zinc-50 border-b border-zinc-200">
                    <tr>
                      <th className="p-3 font-semibold">Feature</th>
                      <th className="p-3 font-bold" style={{ color: accent, backgroundColor: `${accent}10` }}>
                        {ourBrand}
                      </th>
                      <th className="p-3 font-semibold text-zinc-500">{competitorBrand}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(Array.isArray(rows) ? rows : []).map((row: { feature?: string; ours?: string; theirs?: string }, idx: number) => (
                      <tr key={idx} className="border-b border-zinc-100 last:border-0">
                        <td className="p-3 font-medium">{row.feature}</td>
                        <td className="p-3 font-bold" style={{ color: accent, backgroundColor: `${accent}08` }}>
                          {row.ours}
                        </td>
                        <td className="p-3 text-zinc-500">{row.theirs}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </section>
        ),
      },

      OfferBox: {
        label: 'Offer Box (Bundle Pricing)',
        fields: {
          badge: { type: 'text', label: 'Offer Eyebrow' },
          heading: { type: 'text', label: 'Headline' },
          subheading: { type: 'text', label: 'Subheading' },
          ctaUrl: { type: 'text', label: 'Base Shopify Cart/Collection URL' },
          tiers: {
            type: 'array',
            label: 'Bundle Tiers',
            arrayFields: {
              name: { type: 'text', label: 'Tier Name' },
              price: { type: 'text', label: 'Price' },
              compareAt: { type: 'text', label: 'Compare At' },
              savings: { type: 'text', label: 'Savings Label' },
              perks: { type: 'text', label: 'Included Perks' },
              ctaLabel: { type: 'text', label: 'Button Label' },
              popular: {
                type: 'radio',
                label: 'Highlight as Most Popular',
                options: [
                  { label: 'No', value: false },
                  { label: 'Yes', value: true },
                ],
              },
            },
          },
        },
        defaultProps: {
          badge: 'LIMITED BUNDLE OFFER',
          heading: 'Choose Your Waterproof Stack',
          subheading: 'Bundle & save up to 42% + lifetime color warranty.',
          ctaUrl: 'https://aurelia-shine.myshopify.com/collections/waterproof-stacks',
          tiers: [
            { name: '1 Piece Starter', price: '$48', compareAt: '$68', savings: 'Save 29%', perks: '1 Piece + Warranty', ctaLabel: 'Shop Single →', popular: false },
            { name: '3-Piece Stack', price: '$108', compareAt: '$186', savings: 'Save 42% + Free Ring', perks: '3 Pieces + Free Ring', ctaLabel: 'Claim Most Popular →', popular: true },
            { name: '5-Piece Vault', price: '$159', compareAt: '$290', savings: 'Save 45%', perks: '5 Pieces + Travel Case', ctaLabel: 'Shop Vault →', popular: false },
          ],
        },
        render: ({ badge, heading, subheading, tiers }) => (
          <section className="px-6 py-10 bg-[#faf8f5] text-zinc-900">
            <div className="max-w-3xl mx-auto">
              <div className="text-center mb-6">
                <span
                  className="inline-block text-[11px] font-bold uppercase px-3 py-1 rounded-full mb-2"
                  style={{ backgroundColor: `${accent}20`, color: accent }}
                >
                  {badge}
                </span>
                <h2 className="text-2xl font-bold mb-1">{heading}</h2>
                <p className="text-sm text-zinc-600">{subheading}</p>
              </div>
              <div className="grid md:grid-cols-3 gap-4">
                {(Array.isArray(tiers) ? tiers : []).map(
                  (
                    t: { name?: string; price?: string; compareAt?: string; savings?: string; perks?: string; ctaLabel?: string; popular?: boolean },
                    i: number
                  ) => (
                    <div
                      key={i}
                      className="relative bg-white rounded-2xl p-5 text-center flex flex-col justify-between shadow-sm"
                      style={{
                        border: t.popular ? `2px solid ${accent}` : '1px solid #e4e4e7',
                      }}
                    >
                      {t.popular && (
                        <span
                          className="absolute -top-3 left-1/2 -translate-x-1/2 text-[10px] font-extrabold text-white px-2.5 py-0.5 rounded-full"
                          style={{ backgroundColor: accent }}
                        >
                          MOST POPULAR
                        </span>
                      )}
                      <div>
                        <div className="font-bold text-base">{t.name}</div>
                        <div className="flex items-baseline justify-center gap-2 my-2">
                          <span className="text-3xl font-extrabold">{t.price}</span>
                          <span className="text-sm text-zinc-400 line-through">{t.compareAt}</span>
                        </div>
                        <div className="text-xs font-bold text-emerald-700 mb-2">{t.savings}</div>
                        <p className="text-xs text-zinc-600 mb-4">{t.perks}</p>
                      </div>
                      <span
                        className="block w-full py-2.5 rounded-lg text-xs font-bold text-white"
                        style={{ backgroundColor: t.popular ? accent : '#18181b' }}
                      >
                        {t.ctaLabel}
                      </span>
                    </div>
                  )
                )}
              </div>
            </div>
          </section>
        ),
      },

      FAQ: {
        label: 'FAQ Accordion',
        fields: {
          heading: { type: 'text', label: 'Heading' },
          items: {
            type: 'array',
            label: 'Questions',
            arrayFields: {
              question: { type: 'text', label: 'Question' },
              answer: { type: 'textarea', label: 'Answer' },
            },
          },
        },
        defaultProps: {
          heading: 'Frequently Asked Questions',
          items: [
            { question: 'Can I wear it in chlorine and saltwater?', answer: 'Yes — vacuum PVD over 316L stainless steel will not tarnish.' },
            { question: 'How fast does shipping arrive?', answer: 'Orders ship same day and arrive in 2–4 business days.' },
          ],
        },
        render: ({ heading, items }) => (
          <section className="px-6 py-8 bg-[#faf8f5] text-zinc-900">
            <div className="max-w-3xl mx-auto">
              <h2 className="text-2xl font-bold text-center mb-5">{heading}</h2>
              <div className="space-y-2.5">
                {(Array.isArray(items) ? items : []).map((it: { question?: string; answer?: string }, i: number) => (
                  <div key={i} className="bg-white border border-zinc-200 rounded-xl p-4">
                    <div className="font-bold text-sm mb-1">{it.question}</div>
                    <div className="text-xs text-zinc-600">{it.answer}</div>
                  </div>
                ))}
              </div>
            </div>
          </section>
        ),
      },

      Guarantee: {
        label: 'Guarantee / Risk Reversal',
        fields: {
          days: { type: 'text', label: 'Guarantee Days' },
          headline: { type: 'text', label: 'Headline' },
          description: { type: 'textarea', label: 'Guarantee Policy' },
        },
        defaultProps: {
          days: '60',
          headline: '60-Day Swim-Test + Lifetime Color Warranty',
          description: 'Wear it daily in the shower, gym, and ocean. If it ever tarnishes, we replace it free forever.',
        },
        render: ({ days, headline, description }) => (
          <section className="px-6 py-6 bg-[#faf8f5]">
            <div className="max-w-3xl mx-auto bg-zinc-900 text-zinc-100 rounded-2xl p-6 flex items-center gap-5">
              <div
                className="w-16 h-16 rounded-xl flex items-center justify-center font-extrabold text-sm text-white shrink-0"
                style={{ backgroundColor: accent }}
              >
                {days}-DAY
              </div>
              <div>
                <h3 className="font-bold text-base mb-1">{headline}</h3>
                <p className="text-xs text-zinc-400 leading-relaxed">{description}</p>
              </div>
            </div>
          </section>
        ),
      },

      StickyCTA: {
        label: 'Sticky Bottom CTA Bar',
        fields: {
          offerText: { type: 'text', label: 'Offer Headline' },
          urgencyText: { type: 'text', label: 'Sub-text / Urgency' },
          ctaLabel: { type: 'text', label: 'CTA Button' },
          ctaUrl: { type: 'text', label: 'Shopify Destination URL' },
        },
        defaultProps: {
          offerText: 'Reader Offer: Save 42% + Free Bonus Ring',
          urgencyText: 'Ships today · 60-day swim test',
          ctaLabel: 'Claim Offer →',
          ctaUrl: 'https://aurelia-shine.myshopify.com/collections/waterproof-stacks',
        },
        render: ({ offerText, urgencyText, ctaLabel }) => (
          <div className="px-6 py-4 bg-[#faf8f5]">
            <div className="max-w-3xl mx-auto bg-zinc-950 text-white rounded-xl px-5 py-3 flex items-center justify-between gap-4 border border-zinc-800">
              <div>
                <div className="text-sm font-bold">{offerText}</div>
                <div className="text-xs text-zinc-400">{urgencyText}</div>
              </div>
              <span className="px-4 py-2 rounded-lg text-xs font-bold text-white shrink-0" style={{ backgroundColor: accent }}>
                {ctaLabel}
              </span>
            </div>
          </div>
        ),
      },

      UGCVideoEmbed: {
        label: 'UGC Video Embed',
        fields: {
          creatorHandle: { type: 'text', label: 'Creator Handle' },
          hookCaption: { type: 'textarea', label: 'Video Hook Caption' },
          title: { type: 'text', label: 'Card Title' },
          summary: { type: 'textarea', label: 'Supporting Copy' },
        },
        defaultProps: {
          creatorHandle: '@claire.swims',
          hookCaption: 'I wore this chain in Maui ocean water for 14 days straight...',
          title: 'Real 30-Day Ocean & Sweat Test',
          summary: 'Side-by-side comparison against a $180 demi-fine necklace.',
        },
        render: ({ creatorHandle, hookCaption, title, summary }) => (
          <section className="px-6 py-6 bg-[#faf8f5] text-zinc-900">
            <div className="max-w-3xl mx-auto bg-white border border-zinc-200 rounded-2xl p-5 grid md:grid-cols-2 gap-5 items-center">
              <div className="bg-zinc-900 text-white rounded-xl p-6 text-center flex flex-col items-center justify-center min-h-[170px] gap-3">
                <div className="w-12 h-12 rounded-full flex items-center justify-center text-lg" style={{ backgroundColor: accent }}>
                  ▶
                </div>
                <div className="text-xs italic text-zinc-200">“{hookCaption}”</div>
              </div>
              <div>
                <span
                  className="inline-block text-[11px] font-bold px-2.5 py-0.5 rounded-full mb-2"
                  style={{ backgroundColor: `${accent}20`, color: accent }}
                >
                  {creatorHandle}
                </span>
                <h3 className="font-bold text-lg mb-1">{title}</h3>
                <p className="text-xs text-zinc-600 leading-relaxed">{summary}</p>
              </div>
            </div>
          </section>
        ),
      },

      QuizToOffer: {
        label: 'Quiz-to-Offer Matcher',
        fields: {
          badge: { type: 'text', label: 'Step Badge' },
          question: { type: 'text', label: 'Quiz Question' },
          options: { type: 'textarea', label: 'Answer Options (1 per line)' },
          resultCopy: { type: 'textarea', label: 'Matched Offer Copy' },
          ctaLabel: { type: 'text', label: 'Result CTA Button' },
          ctaUrl: { type: 'text', label: 'Shopify Destination URL' },
        },
        defaultProps: {
          badge: '30-SECOND STACK MATCHER',
          question: 'Which everyday look fits your routine best?',
          options: 'Clean Minimalist\nLayered Statement\nActive Swim & Pilates',
          resultCopy: 'Unlocked: 42% off your matched 3-piece waterproof stack + free stacking ring.',
          ctaLabel: 'Unlock My Custom Stack →',
          ctaUrl: 'https://aurelia-shine.myshopify.com/collections/waterproof-stacks',
        },
        render: ({ badge, question, options, resultCopy, ctaLabel }) => (
          <section className="px-6 py-8 bg-[#faf8f5] text-zinc-900">
            <div className="max-w-3xl mx-auto bg-white border border-zinc-200 rounded-2xl p-6">
              <span
                className="inline-block text-[11px] font-bold uppercase px-2.5 py-0.5 rounded-full mb-2"
                style={{ backgroundColor: `${accent}20`, color: accent }}
              >
                {badge}
              </span>
              <h2 className="text-xl font-bold mb-4">{question}</h2>
              <div className="grid md:grid-cols-3 gap-3 mb-4">
                {String(options || '')
                  .split('\n')
                  .filter(Boolean)
                  .map((o, i) => (
                    <div key={i} className="border border-zinc-200 bg-zinc-50 rounded-lg p-3 text-xs font-semibold text-center">
                      {o}
                    </div>
                  ))}
              </div>
              <div className="border-t border-zinc-100 pt-4 flex flex-wrap items-center justify-between gap-3">
                <p className="text-xs text-zinc-600">{resultCopy}</p>
                <span className="px-4 py-2 rounded-lg text-xs font-bold text-white" style={{ backgroundColor: accent }}>
                  {ctaLabel}
                </span>
              </div>
            </div>
          </section>
        ),
      },
    },
  };
}
