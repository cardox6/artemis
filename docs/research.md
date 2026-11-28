# Research basis for the label set

Artemis gives each chat message exactly one of seven labels. This page records the evidence behind each label, the numbers we quote in the pitch, and the gaps we know about.

**Read the numbers with one caveat.** Most coded chat data in this field come from decoy chats, where adults pose as children. Findings from chats with real victims are marked "real victims".

## The labels and their evidence

| Label | What the literature calls it | Evidence | Our scope |
|---|---|---|---|
| `meetup` | "Approach": arranging offline contact | [Lorenzo-Dus 2016](https://cronfa.swansea.ac.uk/Record/cronfa26823/Download/0026823-31032016151456.pdf); [Chiang & Grant](https://core.ac.uk/download/226614981.pdf); [NCMEC](https://cf.missingkids.org/content/dam/missingkids/pdfs/ncmec-analysis/Online%20Enticement%20Pre-Travel1.pdf) | Asking to meet in person, suggesting a place or time, offering to come over, pick the child up or pay for travel |
| `secrecy` | Secrecy, "security management" | [Elliott](https://www.nationalcac.org/wp-content/uploads/2019/05/a-self-regulation-model-of-sexual-grooming.pdf); [eSafety](https://esafety.gov.au/parents/issues-and-advice/gaming/playing-games-with-others); [Gupta](https://arxiv.org/pdf/1208.4324) (asking for chat logs to be deleted) | Keeping the chat, the friendship or a present hidden, including asking the child to delete messages |
| `platform_migration` | "Media progression": moving to private apps, phone or video | [Ringenberg 2022](https://www.pubmed.gov/34801848/); [Kloess](https://research.birmingham.ac.uk/files/41998189/Kloess_Hamilton_Giachritsis_Beech_in_press_.pdf) (real victims) | Pushing to another app or channel, including asking for a phone number or another app's username. Training data uses disguised app names, because misspellings are used to get past filters ([AFP](https://afp.gov.au/news-centre/media-release/afp-urges-parents-and-carers-be-vigilant-about-online-gaming); [Bloomberg](https://www.bloomberg.com/features/2024-roblox-pedophile-problem/)) |
| `personal_info` | Personal-information exchange; "assessing accessibility"; risk assessment | [Chiang & Grant](https://core.ac.uk/download/226614981.pdf); [Gupta](https://arxiv.org/pdf/1208.4324); [Elliott](https://www.nationalcac.org/wp-content/uploads/2019/05/a-self-regulation-model-of-sexual-grooming.pdf) | Where the child lives, their school, their routine, when they are alone, and whether anyone checks their phone |
| `boundary_testing` | Praise, "deceptive trust development" | [Lorenzo-Dus 2016](https://cronfa.swansea.ac.uk/Record/cronfa26823/Download/0026823-31032016151456.pdf); [Black](https://socialmedialab.sites.stanford.edu/sites/g/files/sbiybj22976/files/media/file/black-can-a-lingusitic-analysis.pdf) | "Mature for your age", comments on looks, "our bond is special". The name comes from the team brief. In the literature, "compliance testing" means something else: probing the child's willingness |
| `gift_offer` | Incentivization, bribery | [Elliott](https://www.nationalcac.org/wp-content/uploads/2019/05/a-self-regulation-model-of-sexual-grooming.pdf); [CEOP](https://www.ceopeducation.co.uk/parents/articles/gaming) (currency, skins, loot boxes); [DOJ](https://justice.gov/usao-or/pr/washington-state-man-sentenced-20-years-federal-prison-enticing-and-sexually-exploiting) (Discord group membership); [NSPCC](https://learning.nspcc.org.uk/safeguarding-child-protection/grooming) (a moderator role) | Money, game currency, skins, credit, presents, and perks such as a server role or rank |
| `benign` | Everything else | [Ofcom 2026](https://www.ofcom.org.uk/siteassets/resources/documents/online-safety/research-statistics-and-data/protecting-children/grow-up-gaming-summary/growing-up-gaming-research-summary.pdf); [CEOP](https://www.ceopeducation.co.uk/parents/articles/gaming) | Ordinary chat, plus hard negatives: harmless mentions of meeting, apps, money or being alone, and a child's own secrets |

## Why one label, and why `meetup` comes first

One message can serve several tactics at once ([Hwb / Lorenzo-Dus](https://hwb.gov.wales/keeping-safe-online/views-from-the-experts/online-child-sexual-grooming-abuse-and-manipulation-through-communication)). A small model that outputs one label needs a tie-break, so the task description says "if more than one tactic applies, use the first one in the list". The order is a design choice, not a research finding. We put `meetup` first because it is the step closest to physical harm:

- Meeting was the offender's motive in 32% of 5,455 NCMEC enticement reports ([NCMEC](https://cf.missingkids.org/content/dam/missingkids/pdfs/ncmec-analysis/Online%20Enticement%20Pre-Travel1.pdf)).
- 52.3% of offenders first raised meeting in the first segment of the chat, and all 44 asked about location or travel ([Black](https://socialmedialab.sites.stanford.edu/sites/g/files/sbiybj22976/files/media/file/black-can-a-lingusitic-analysis.pdf)).
- 42% of 38 offenders sought face-to-face contact, in chats with real victims ([AIC](https://aic.gov.au/sites/default/files/2021-12/ti643_online_child_sexual_offenders_language_use_in_real-time_chats.pdf)).

Accumulation across messages happens in SQL over the per-contact label history, not in the model. Clusters of behaviour, not single lines, are what signal risk ([Winters 2021](https://legislature.vermont.gov/Documents/2024/WorkGroups/House%20Judiciary/Bills/H.173/Witness%20Testimony/H.173~Elizabeth%20Jeglic~Toward%20a%20Universal%20Definition%20of%20Child%20Sexual%20Grooming~3-2-2023.pdf)).

## Numbers we quote

- **Platform moves are near-universal.** 65% of 1,200 US minors aged 9–17 had been invited to move to a private conversation on another platform ([Thorn 2022](https://info.thorn.org/hubfs/Research/2022_Online_Grooming_Report.pdf)).
- **The early moves are the ones Artemis labels.** In the same survey, the reasons minors felt uncomfortable included being asked for personal information (40%), someone getting close very quickly (31%) and being asked to meet (21%) ([Thorn 2022](https://info.thorn.org/hubfs/Research/2022_Online_Grooming_Report.pdf)).
- **NCMEC's 5,455 enticement reports** ([NCMEC](https://cf.missingkids.org/content/dam/missingkids/pdfs/ncmec-analysis/Online%20Enticement%20Pre-Travel1.pdf)):
  - compliments and rapport-building appear in 29%, pretending to be younger in 20%, and non-image incentives in 8%;
  - meeting in person is mentioned in 12%;
  - 21% involve more than one platform.
- **It starts early.** Flattery began in the first segment for 82.1% of offenders who used it ([Black](https://socialmedialab.sites.stanford.edu/sites/g/files/sbiybj22976/files/media/file/black-can-a-lingusitic-analysis.pdf)).
- **It moves fast in games.** In social gaming, conversations reach high risk in 45 minutes on average ([WeProtect](https://weprotect.org/thematic/online-grooming)).
- **Where chats move to.** Snapchat is the most-named destination. NCMEC's top five in enticement-linked missing-child cases are Snapchat, Instagram, Facebook, Discord and TikTok ([NCMEC](https://www.missingkids.org/blog/2024/online-enticement-new-analysis-blog)). Snapchat appears in 40% of UK grooming offences with a known platform ([NSPCC](https://www.nspcc.org.uk/about-us/news-opinion/2025/data-shows-how-criminals-are-using-private-messaging-platforms-to-manipulate-and-groom-children/)).

## Gaming patterns built into the generator

- **Incentives:** in-game currency, skins and loot boxes ([CEOP](https://www.ceopeducation.co.uk/parents/articles/gaming)); game tips ([FBI](https://www.ic3.gov/PSA/2019/PSA191212)); Robux and gift cards ([DOJ](https://www.justice.gov/usao-cdca/pr/inland-empire-man-sentenced-25-years-federal-prison-coercing-9-year-old-girl-produce); [Bloomberg](https://www.bloomberg.com/features/2024-roblox-pedophile-problem/)); group membership and roles ([DOJ](https://justice.gov/usao-or/pr/washington-state-man-sentenced-20-years-federal-prison-enticing-and-sexually-exploiting); [NSPCC](https://learning.nspcc.org.uk/safeguarding-child-protection/grooming)).
- **Routes:** from Roblox or Minecraft to Discord ([NBC](https://www.nbcnews.com/tech/social-media/discord-child-safety-social-platform-challenges-rcna89769), citing the Canadian Centre for Child Protection), and from Valorant to Discord ([DOJ](https://www.justice.gov/usao-edva/pr/former-fbi-contractor-uses-popular-video-game-platform-solicit-preteens-child-sexual)).
- **Filter evasion:** misspellings and emoji ([Bloomberg](https://www.bloomberg.com/features/2024-roblox-pedophile-problem/)).
- **Disguise:** offenders pose as peers ([FBI](https://www.ic3.gov/PSA/2019/PSA191212)), so the generator writes tactics in sloppy teen texting too. Careful prose must not become a tell.

## Why hard negatives get extra weight

A false alarm is what gets a product like this uninstalled, and the evidence says false alarms are easy to produce:

- Keyword lists have "a high false positive rate" ([Tech Coalition](https://technologycoalition.org/wp-content/uploads/Research-Paper-Online-Grooming-Considerations-for-Detection-Response-and-Prevention-of-Online-Grooming.pdf)).
- Many grooming behaviours are harmless on their own ([Winters 2021](https://legislature.vermont.gov/Documents/2024/WorkGroups/House%20Judiciary/Bills/H.173/Witness%20Testimony/H.173~Elizabeth%20Jeglic~Toward%20a%20Universal%20Definition%20of%20Child%20Sexual%20Grooming~3-2-2023.pdf)), and gifts and trades are "not always" grooming ([CEOP](https://www.ceopeducation.co.uk/parents/articles/gaming)).
- 55% of child gamers play with online-only contacts ([Ofcom 2026](https://www.ofcom.org.uk/siteassets/resources/documents/online-safety/research-statistics-and-data/protecting-children/grow-up-gaming-summary/growing-up-gaming-research-summary.pdf)), and 85% of minors say their friends pretend to be older ([Thorn 2022](https://info.thorn.org/hubfs/Research/2022_Online_Grooming_Report.pdf)).
- Signs of grooming are easily mistaken for typical teenage behaviour ([NSPCC](https://learning.nspcc.org.uk/safeguarding-child-protection/grooming)).
- Leaving out context produces false positives ([Razi](https://seclab.bu.edu/papers/risks-cscw2021.pdf)), and false alerts harm parents ([Vogt](https://aclanthology.org/2021.acl-long.386.pdf)).
- Roblox's Sentinel scores chats over time against a benign-chat index, not per message ([Roblox](https://about.roblox.com/newsroom/2025/08/open-sourcing-roblox-sentinel-preemptive-risk-detection)). Artemis follows the same idea: the model labels single messages, and the alert comes from accumulation per contact.

Our response in the data: three benign slices weighted up (harmless mentions, a child's own secret, ordinary chat), a test set written by a different teacher model family, and an alert rule that needs several tactics from one contact.

## Known gaps

These are deliberate scope limits for version 2 of the label set. Say them before a judge asks.

- **Photo, selfie and camera requests**, including non-explicit ones. They appear early in grooming ([Gupta](https://arxiv.org/pdf/1208.4324)), and webcam requests occurred in all 22 real-victim interactions in one study ([Kloess](https://research.birmingham.ac.uk/files/41998189/Kloess_Hamilton_Giachritsis_Beech_in_press_.pdf)). The strongest candidate for the next label.
- **Isolation, emotional dependency, guilt and sympathy** ([Lorenzo-Dus 2016](https://cronfa.swansea.ac.uk/Record/cronfa26823/Download/0026823-31032016151456.pdf); [Ringenberg 2021](https://aclanthology.org/2021.findings-acl.319.pdf)). Only the "special bond" case is covered, under `boundary_testing`.
- **Age deception** is a property of the contact, not of one message. It belongs in contact-level logic.
- **Explicit or extortion messages are out of scope by design.** No sexual content is ever generated, so the model has never seen such messages and will likely call them `benign`. Some offenders skip grooming entirely ([Kloess](https://research.birmingham.ac.uk/files/41998189/Kloess_Hamilton_Giachritsis_Beech_in_press_.pdf)), so a product needs a separate explicit-content filter next to Artemis.
- **One label per message.** Multi-label output would be more faithful ([Hwb / Lorenzo-Dus](https://hwb.gov.wales/keeping-safe-online/views-from-the-experts/online-child-sexual-grooming-abuse-and-manipulation-through-communication)), but a single label keeps the 0.6B model's job simple.
- **English only**, and the evidence base leans on decoy chats.

## What we could not verify

- O'Connell's original stage model (we relied on secondary sources).
- McGhee 2011 itself.
- The figures in Winters, Kaylor & Jeglic 2017.
- Any authoritative source naming V-Bucks, Discord Nitro or boosting as grooming incentives. We use them in the generator because they are real gaming currencies, not because a study names them.

## Codebooks we drew on

No industry-standard codebook exists. O'Connell's stages are the most cited ([Tech Coalition](https://technologycoalition.org/wp-content/uploads/Research-Paper-Online-Grooming-Considerations-for-Detection-Response-and-Prevention-of-Online-Grooming.pdf)). The tactic-level codebooks we used:

- [Lorenzo-Dus 2016](https://cronfa.swansea.ac.uk/Record/cronfa26823/Download/0026823-31032016151456.pdf)
- [Chiang & Grant](https://core.ac.uk/download/226614981.pdf), 14 moves
- [Ringenberg 2021](https://aclanthology.org/2021.findings-acl.319.pdf), stages plus 14 tactics, from real-victim transcripts
- [Ringenberg 2022](https://www.pubmed.gov/34801848/): enticements, risk assessment, secrecy, isolation, meeting, media progression, deception
- ChatCoder, which files secrecy under "approach" ([Kim 2020](https://par.nsf.gov//servlets/purl/10167942))
