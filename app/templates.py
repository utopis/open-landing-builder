"""Four high-converting DTC Puck landing page templates (Advertorial, Listicle, Comparison, Quiz-to-Offer)."""

from __future__ import annotations

from typing import Any


def get_page_templates() -> list[dict[str, Any]]:
    return [
        {
            "id": "listicle",
            "name": "Listicle (\"7 Reasons\")",
            "description": "High-converting Meta/TikTok prospecting pre-lander breaking down 7 reasons buyers switch.",
            "theme": {
                "accentColor": "#d97706",
                "backgroundColor": "#faf8f5",
                "textColor": "#18181b",
            },
            "puck_data": {
                "root": {"props": {"title": "7 Reasons Waterproof 18k PVD Gold"}},
                "content": [
                    {
                        "type": "Hero",
                        "props": {
                            "id": "hero-1",
                            "eyebrow": "2026 JEWELRY MATERIALS REPORT",
                            "headline": "7 Reasons 48,000+ Women Ditched Tarnished Jewelry for Waterproof 18k PVD Gold",
                            "subheadline": "Shower, swim, and sweat in vacuum-bonded 18k PVD over surgical 316L steel — without turning your skin green or paying $400 for solid gold.",
                            "socialProof": "4.9/5 from 14,280+ verified reviews",
                            "ctaLabel": "Build Your Waterproof Stack (Save 35%) →",
                            "microCopy": "60-Day Swim & Sweat Test · Lifetime Color Warranty",
                            "ctaUrl": "https://aurelia-shine.myshopify.com/collections/waterproof-stacks",
                        },
                    },
                    {
                        "type": "ListicleItem",
                        "props": {
                            "id": "list-1",
                            "number": "01",
                            "statBadge": "10x Thicker Bonding",
                            "headline": "Vacuum PVD Coating Never Peels in the Shower or Ocean",
                            "body": "Traditional flash-plated jewelry rubs off in 14 days because gold sits loosely on brass. Our Physical Vapor Deposition bonds real 18k gold to 316L stainless steel at the molecular level.",
                            "ctaLabel": "See the 30-day saltwater lab test",
                            "ctaUrl": "https://aurelia-shine.myshopify.com/products/solstice-herringbone",
                        },
                    },
                    {
                        "type": "ListicleItem",
                        "props": {
                            "id": "list-2",
                            "number": "02",
                            "statBadge": "Zero Green Skin",
                            "headline": "100% Nickel-Free & Safe for Sensitive Ears and Necks",
                            "body": "Green necks come from copper and cheap brass oxidizing with sweat. Surgical-grade 316L steel is completely inert, hypoallergenic, and dermatologist approved.",
                            "ctaLabel": "Shop sensitive-skin bestsellers",
                            "ctaUrl": "https://aurelia-shine.myshopify.com/products/solstice-herringbone",
                        },
                    },
                    {
                        "type": "BeforeAfter",
                        "props": {
                            "id": "ba-1",
                            "timeframe": "After 90 Days of Daily Gym, Shower & Beach Wear",
                            "heading": "Why Ordinary Gold Vermeil Fails So Fast",
                            "beforeTitle": "Standard Gold-Plated ($95–$180)",
                            "beforePoints": "Fades to brassy silver after 3 weeks\nLeaves green residue after workouts\nMust remove before every shower\nZero color warranty after 30 days",
                            "afterTitle": "Aurelia 18k PVD Waterproof ($48)",
                            "afterPoints": "Identical 18k luster after 365+ showers\nHypoallergenic 316L surgical core\nOcean, pool, lotion & perfume proof\nLifetime free color replacement guarantee",
                        },
                    },
                    {
                        "type": "UGCVideoEmbed",
                        "props": {
                            "id": "ugc-1",
                            "creatorHandle": "@claire.swims",
                            "hookCaption": "I wore my Aurelia herringbone chain through 2 weeks in Maui — ocean, chlorine, SPF 50. Zero tarnish.",
                            "title": "Unfiltered 30-Day Ocean & Sweat Stress Test",
                            "summary": "Watch Claire submerge both a $160 vermeil chain and Aurelia's $48 PVD chain side-by-side.",
                        },
                    },
                    {
                        "type": "OfferBox",
                        "props": {
                            "id": "offer-1",
                            "badge": "READER EXCLUSIVE BUNDLE",
                            "heading": "Claim Up to 42% Off Your Waterproof Stack",
                            "subheading": "Mix and match chains, hoops, and rings. Free express shipping included.",
                            "ctaUrl": "https://aurelia-shine.myshopify.com/cart/add",
                            "tiers": [
                                {
                                    "name": "1 Piece Starter",
                                    "price": "$48",
                                    "compareAt": "$68",
                                    "savings": "Save 29%",
                                    "perks": "1 Waterproof 18k Piece + Lifetime Color Warranty",
                                    "ctaLabel": "Shop Single Piece →",
                                    "popular": False,
                                },
                                {
                                    "name": "3-Piece Signature Stack",
                                    "price": "$108",
                                    "compareAt": "$186",
                                    "savings": "Save 42% + Free Ring",
                                    "perks": "3 Waterproof Pieces + Free Bonus Ring + Express Shipping",
                                    "ctaLabel": "Claim Most Popular Stack →",
                                    "popular": True,
                                },
                                {
                                    "name": "5-Piece Capsule Vault",
                                    "price": "$159",
                                    "compareAt": "$290",
                                    "savings": "Save 45% + Travel Case",
                                    "perks": "5 Pieces + Velvet Travel Case + Priority Support",
                                    "ctaLabel": "Shop Full Vault →",
                                    "popular": False,
                                },
                            ],
                        },
                    },
                    {
                        "type": "ReviewWall",
                        "props": {
                            "id": "rev-1",
                            "heading": "48,000+ Daily Wearers Never Take It Off",
                            "reviews": [
                                {
                                    "headline": "Haven't taken it off since July",
                                    "quote": "Hot yoga, ocean swims, daily showers. Still looks brand new next to my solid 14k wedding band.",
                                    "author": "Hannah R., Austin TX",
                                },
                                {
                                    "headline": "Saved me $600 on fine jewelry",
                                    "quote": "I used to buy $150 vermeil pieces that tarnished in a month. Bought the 3-piece stack and immediately ordered two more.",
                                    "author": "Priya K., San Diego CA",
                                },
                                {
                                    "headline": "Zero irritation on sensitive ears",
                                    "quote": "Even expensive gold-filled hoops made my ears itch. I sleep in these huggies every night.",
                                    "author": "Lauren M., Miami FL",
                                },
                            ],
                        },
                    },
                    {
                        "type": "Guarantee",
                        "props": {
                            "id": "guar-1",
                            "days": "60",
                            "headline": "60-Day Swim-Test + Lifetime Color Warranty",
                            "description": "Wear your pieces in the shower, gym, pool, and ocean for 60 days. If a piece ever loses its 18k gold shine, we replace it free — forever.",
                        },
                    },
                    {
                        "type": "FAQ",
                        "props": {
                            "id": "faq-1",
                            "heading": "Common Questions Before You Order",
                            "items": [
                                {
                                    "question": "Can I really wear this in chlorine pools and saltwater?",
                                    "answer": "Yes. Vacuum PVD bonding seals the 18k gold finish directly into surgical 316L stainless steel so salt, sweat, and chlorine cannot corrode it.",
                                },
                                {
                                    "question": "Does the color match real 14k/18k solid gold?",
                                    "answer": "We color-matched our PVD chamber specifically to warm 14k/18k fine gold — never overly brassy or orange.",
                                },
                                {
                                    "question": "How fast does shipping arrive?",
                                    "answer": "Orders placed before 2pm EST ship same day from our US fulfillment center (2–4 business days delivery).",
                                },
                            ],
                        },
                    },
                    {
                        "type": "StickyCTA",
                        "props": {
                            "id": "sticky-1",
                            "offerText": "Reader Offer: Up to 42% Off + Free Bonus Ring",
                            "urgencyText": "Ships today · 60-Day Swim Guarantee",
                            "ctaLabel": "Claim Stack Offer →",
                            "ctaUrl": "https://aurelia-shine.myshopify.com/collections/waterproof-stacks",
                        },
                    },
                ],
            },
        },
        {
            "id": "advertorial",
            "name": "Editorial Advertorial",
            "description": "Long-form story-led editorial page with founder narrative, proof, and native bundle transition.",
            "theme": {
                "accentColor": "#b45309",
                "backgroundColor": "#fdfcf9",
                "textColor": "#1c1917",
            },
            "puck_data": {
                "root": {"props": {"title": "Editorial Advertorial"}},
                "content": [
                    {
                        "type": "Hero",
                        "props": {
                            "id": "adv-hero-1",
                            "eyebrow": "CONSUMER MATERIALS INVESTIGATION · 4 MIN READ",
                            "headline": "Why Your $200 Gold Necklace Turns Green in 3 Weeks (And The $48 Shower-Proof Fix)",
                            "subheadline": "A former watch-case engineer explains the dirty secret behind 'demi-fine' jewelry markups — and the vacuum-bonded coating that lasts for years.",
                            "socialProof": "Featured in Modern Style Digest · 14,200+ 5-star reviews",
                            "ctaLabel": "Check Availability & Bundle Pricing →",
                            "microCopy": "Direct-to-consumer pricing · Lifetime color guarantee",
                            "ctaUrl": "https://aurelia-shine.myshopify.com/products/solstice-herringbone",
                        },
                    },
                    {
                        "type": "FounderStory",
                        "props": {
                            "id": "adv-founder-1",
                            "founderName": "Elena Vance",
                            "founderTitle": "Founder, Aurelia Swim & Shine · Former Luxury Watch Coating Engineer",
                            "heading": "“Luxury dive watches survive 300 meters of saltwater. Why couldn't my $220 necklace survive one hot shower?”",
                            "story": "After spending over $1,400 on trendy demi-fine necklaces that oxidized within a single summer, Elena brought dive-watch Physical Vapor Deposition (PVD) metallurgy into everyday jewelry — cutting retail markups by 70%.",
                            "pullQuote": "Once you bond real 18k gold inside a vacuum chamber onto surgical steel, sweat and perfume simply cannot penetrate it.",
                        },
                    },
                    {
                        "type": "BeforeAfter",
                        "props": {
                            "id": "adv-ba-1",
                            "timeframe": "Side-by-Side 60-Day Wear Study",
                            "heading": "Electroplating vs. Vacuum PVD Bonding",
                            "beforeTitle": "Traditional Electroplated Vermeil",
                            "beforePoints": "0.5 micron porous coating\nSweat & SPF corrode base metal quickly\nRetail price inflated 6–8x",
                            "afterTitle": "Aurelia Vacuum-Bonded 18k PVD",
                            "afterPoints": "Molecularly fused multi-layer gold\nZero tarnish in ocean, pool, or shower\nDirect pricing starting at $48",
                        },
                    },
                    {
                        "type": "OfferBox",
                        "props": {
                            "id": "adv-offer-1",
                            "badge": "EDITORIAL READER SAVINGS",
                            "heading": "Try the Aurelia Waterproof Stack Risk-Free",
                            "subheading": "Lock in our reader-only bundle discount before current batch inventory sells out.",
                            "ctaUrl": "https://aurelia-shine.myshopify.com/collections/waterproof-stacks",
                            "tiers": [
                                {
                                    "name": "Single Bestseller",
                                    "price": "$48",
                                    "compareAt": "$68",
                                    "savings": "Save 29%",
                                    "perks": "Solstice Herringbone Chain + Warranty",
                                    "ctaLabel": "Order 1 Piece →",
                                    "popular": False,
                                },
                                {
                                    "name": "3-Piece Daily Stack",
                                    "price": "$108",
                                    "compareAt": "$186",
                                    "savings": "Save 42% + Free Ring",
                                    "perks": "Chain + Huggies + Bracelet + Free Ring",
                                    "ctaLabel": "Claim 3-Piece Stack →",
                                    "popular": True,
                                },
                                {
                                    "name": "Gift Vault (5 Pieces)",
                                    "price": "$159",
                                    "compareAt": "$290",
                                    "savings": "Save 45%",
                                    "perks": "5 Pieces + Travel Case + Express Ship",
                                    "ctaLabel": "Order 5-Piece Vault →",
                                    "popular": False,
                                },
                            ],
                        },
                    },
                    {
                        "type": "Guarantee",
                        "props": {
                            "id": "adv-guar-1",
                            "days": "60",
                            "headline": "Lifetime Tarnish-Free Replacement Promise",
                            "description": "Test it in the shower, gym, and ocean. Never fades, never turns your skin green, or we replace it free.",
                        },
                    },
                    {
                        "type": "StickyCTA",
                        "props": {
                            "id": "adv-sticky-1",
                            "offerText": "Save up to 42% on the Waterproof Daily Stack",
                            "urgencyText": "In stock · Ships in 24 hours",
                            "ctaLabel": "Check Availability →",
                            "ctaUrl": "https://aurelia-shine.myshopify.com/collections/waterproof-stacks",
                        },
                    },
                ],
            },
        },
        {
            "id": "comparison",
            "name": "Us vs. Them Comparison",
            "description": "High-intent mid-funnel & retargeting page comparing value, durability, and price against category leaders.",
            "theme": {
                "accentColor": "#d97706",
                "backgroundColor": "#fafafa",
                "textColor": "#18181b",
            },
            "puck_data": {
                "root": {"props": {"title": "Comparison Breakdown"}},
                "content": [
                    {
                        "type": "Hero",
                        "props": {
                            "id": "cmp-hero-1",
                            "eyebrow": "SIDE-BY-SIDE 2026 BUYER'S GUIDE",
                            "headline": "Aurelia 18k PVD vs. Traditional Demi-Fine Gold Vermeil: Full Breakdown",
                            "subheadline": "We compared durability, salt-water resistance, skin safety, and price per wear across 6 top jewelry brands.",
                            "socialProof": "Rated #1 Best Value Waterproof Jewelry 2026",
                            "ctaLabel": "Compare Bundles & Save 42% →",
                            "microCopy": "Zero markup · Lifetime color guarantee",
                            "ctaUrl": "https://aurelia-shine.myshopify.com/collections/waterproof-stacks",
                        },
                    },
                    {
                        "type": "ComparisonChart",
                        "props": {
                            "id": "cmp-chart-1",
                            "heading": "Feature-by-Feature Durability & Price Test",
                            "ourBrand": "Aurelia 18k PVD",
                            "competitorBrand": "Traditional Vermeil Brands",
                            "rows": [
                                {"feature": "100% Shower, Pool & Ocean Proof", "ours": "✓ Yes (Lab Certified)", "theirs": "✕ Remove before water"},
                                {"feature": "Core Metal", "ours": "✓ Surgical 316L Steel", "theirs": "Brass / Sterling Silver"},
                                {"feature": "Sweat & Perfume Safe", "ours": "✓ Zero oxidation", "theirs": "✕ Tarnishes in weeks"},
                                {"feature": "Average Herringbone Chain Price", "ours": "✓ $48", "theirs": "$148 – $240"},
                                {"feature": "Lifetime Color Warranty", "ours": "✓ Included Free", "theirs": "✕ 30-day return only"},
                            ],
                        },
                    },
                    {
                        "type": "OfferBox",
                        "props": {
                            "id": "cmp-offer-1",
                            "badge": "DIRECT-TO-CONSUMER PRICING",
                            "heading": "Upgrade Your Everyday Stack for Less Than 1 Competitor Chain",
                            "subheading": "Get 3 waterproof pieces for less than the price of a single traditional vermeil necklace.",
                            "ctaUrl": "https://aurelia-shine.myshopify.com/collections/waterproof-stacks",
                            "tiers": [
                                {
                                    "name": "Single Chain",
                                    "price": "$48",
                                    "compareAt": "$68",
                                    "savings": "Save 29%",
                                    "perks": "1 Waterproof Chain",
                                    "ctaLabel": "Shop Single →",
                                    "popular": False,
                                },
                                {
                                    "name": "3-Piece Best Value",
                                    "price": "$108",
                                    "compareAt": "$186",
                                    "savings": "Save 42% + Free Ring",
                                    "perks": "3 Waterproof Pieces + Free Ring",
                                    "ctaLabel": "Get 3-Piece Stack →",
                                    "popular": True,
                                },
                                {
                                    "name": "5-Piece Complete Set",
                                    "price": "$159",
                                    "compareAt": "$290",
                                    "savings": "Save 45%",
                                    "perks": "5 Waterproof Pieces + Velvet Case",
                                    "ctaLabel": "Get 5-Piece Set →",
                                    "popular": False,
                                },
                            ],
                        },
                    },
                    {
                        "type": "FAQ",
                        "props": {
                            "id": "cmp-faq-1",
                            "heading": "Switching Questions Answered",
                            "items": [
                                {
                                    "question": "Why is Aurelia so much less expensive than retail brands?",
                                    "answer": "We sell 100% direct online and skip department-store and flagship retail markups while investing directly in PVD vacuum metallurgy.",
                                },
                                {
                                    "question": "Will the clasp break or fade?",
                                    "answer": "Every clasp, jump ring, and extender chain is solid 316L stainless steel coated in the same 18k PVD chamber.",
                                },
                            ],
                        },
                    },
                    {
                        "type": "StickyCTA",
                        "props": {
                            "id": "cmp-sticky-1",
                            "offerText": "3 Waterproof Pieces for $108 (vs. $180+ for 1 Vermeil Chain)",
                            "urgencyText": "60-day wear test · Free returns",
                            "ctaLabel": "Build Your Stack →",
                            "ctaUrl": "https://aurelia-shine.myshopify.com/collections/waterproof-stacks",
                        },
                    },
                ],
            },
        },
        {
            "id": "quiz",
            "name": "Quiz-to-Offer Funnel",
            "description": "Interactive 30-second style quiz that captures micro-commitments and unlocks a tailored bundle.",
            "theme": {
                "accentColor": "#d97706",
                "backgroundColor": "#faf8f5",
                "textColor": "#18181b",
            },
            "puck_data": {
                "root": {"props": {"title": "30-Second Stack Quiz"}},
                "content": [
                    {
                        "type": "Hero",
                        "props": {
                            "id": "qz-hero-1",
                            "eyebrow": "INTERACTIVE STYLE MATCHER",
                            "headline": "Find Your Everyday Waterproof Gold Stack in 30 Seconds",
                            "subheadline": "Pick your daily vibe below to unlock a custom 3-piece bundle recommendation + a free waterproof stacking ring.",
                            "socialProof": "Over 92,000 custom stacks matched",
                            "ctaLabel": "Skip to Bestseller Bundles →",
                            "microCopy": "Instant recommendation · No email required",
                            "ctaUrl": "https://aurelia-shine.myshopify.com/collections/waterproof-stacks",
                        },
                    },
                    {
                        "type": "QuizToOffer",
                        "props": {
                            "id": "qz-main-1",
                            "badge": "STEP 1 OF 1 · INSTANT MATCH",
                            "question": "Which everyday look fits your routine best?",
                            "options": "Clean Minimalist (Fine Herringbone + Mini Huggies)\nLayered Statement (Chunky Box Chain + Hoops)\nActive Swim & Pilates (Sweatproof Studs + Rope Chain)",
                            "resultCopy": "Your matched 3-piece waterproof bundle is in stock today — including 42% off + a complimentary stacking ring.",
                            "ctaLabel": "Unlock My Matched Stack (42% Off) →",
                            "ctaUrl": "https://aurelia-shine.myshopify.com/collections/waterproof-stacks",
                        },
                    },
                    {
                        "type": "ReviewWall",
                        "props": {
                            "id": "qz-rev-1",
                            "heading": "What Quiz Matchers Say",
                            "reviews": [
                                {
                                    "headline": "Nailed my exact everyday aesthetic",
                                    "quote": "I picked Clean Minimalist and have worn the exact 3 pieces nonstop for 4 months.",
                                    "author": "Madison T., Seattle WA",
                                },
                                {
                                    "headline": "Best gift I bought myself",
                                    "quote": "Zero guesswork on layering lengths — the 16\" and 18\" chains sit together seamlessly.",
                                    "author": "Sofia G., Denver CO",
                                },
                                {
                                    "headline": "Gym to dinner without switching",
                                    "quote": "Survived spin class, beach vacation, and daily showers with zero fading.",
                                    "author": "Rachel B., Chicago IL",
                                },
                            ],
                        },
                    },
                    {
                        "type": "Guarantee",
                        "props": {
                            "id": "qz-guar-1",
                            "days": "60",
                            "headline": "Love Your Stack or Swap Free for 60 Days",
                            "description": "Free exchanges on chain lengths and ring sizes plus our lifetime waterproof color warranty.",
                        },
                    },
                ],
            },
        },
    ]
