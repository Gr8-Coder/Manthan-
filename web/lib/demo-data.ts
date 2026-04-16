import type { DashboardSnapshot } from "@/lib/types";

export const demoSnapshot: DashboardSnapshot = {
  sourceMode: "Demo snapshot",
  lastUpdated: "2026-04-04T10:30:00Z",
  metrics: [
    {
      label: "Contacts reached",
      value: "8,420",
      delta: "+18.4%",
      helper: "Across GMass campaigns and WhatsApp follow-up sheets",
      tone: "positive",
    },
    {
      label: "Reply rate",
      value: "11.7%",
      delta: "+2.1 pts",
      helper: "Qualified replies vs. total contacts reached",
      tone: "positive",
    },
    {
      label: "Meetings booked",
      value: "126",
      delta: "+14 this week",
      helper: "Phone calls, Google Meet, and distributor callbacks",
      tone: "neutral",
    },
    {
      label: "Coverage depth",
      value: "27 cities",
      delta: "63% engaged",
      helper: "Cities with at least one active distributor discussion",
      tone: "attention",
    },
  ],
  funnel: [
    { stage: "Reached", count: 8420, conversion: 100 },
    { stage: "Opened", count: 4385, conversion: 52.1 },
    { stage: "Clicked", count: 1879, conversion: 22.3 },
    { stage: "Replied", count: 986, conversion: 11.7 },
    { stage: "Meetings", count: 126, conversion: 1.5 },
    { stage: "Follow-ups", count: 391, conversion: 4.6 },
  ],
  campaigns: [
    {
      name: "North distributor restart",
      channel: "GMass",
      contacts: 2150,
      openRate: 57.2,
      replyRate: 14.2,
      meetingRate: 2.4,
    },
    {
      name: "Agri retail expansion",
      channel: "Email + WhatsApp",
      contacts: 1730,
      openRate: 49.5,
      replyRate: 10.8,
      meetingRate: 1.8,
    },
    {
      name: "Urban dealer reactivation",
      channel: "GMass",
      contacts: 2480,
      openRate: 51.1,
      replyRate: 8.9,
      meetingRate: 1.2,
    },
    {
      name: "Premium mixer outreach",
      channel: "Phone-first",
      contacts: 2060,
      openRate: 54.8,
      replyRate: 12.6,
      meetingRate: 2.1,
    },
  ],
  cityCoverage: [
    { city: "Lucknow", targetDistributors: 18, engagedDistributors: 13, meetings: 7 },
    { city: "Indore", targetDistributors: 11, engagedDistributors: 8, meetings: 5 },
    { city: "Jaipur", targetDistributors: 15, engagedDistributors: 9, meetings: 6 },
    { city: "Nagpur", targetDistributors: 12, engagedDistributors: 6, meetings: 4 },
    { city: "Pune", targetDistributors: 16, engagedDistributors: 11, meetings: 8 },
  ],
  intents: [
    { label: "Interested", value: 42 },
    { label: "Needs pricing", value: 19 },
    { label: "Follow-up later", value: 15 },
    { label: "Not relevant", value: 8 },
  ],
  sentiments: [
    { label: "Positive", value: 33 },
    { label: "Neutral", value: 22 },
    { label: "Concerned", value: 11 },
    { label: "Negative", value: 6 },
  ],
  objections: [
    "Margin expectations are unclear for new territories.",
    "Competitor already offers faster replacement cycles.",
    "Need stronger local marketing support before onboarding.",
    "Wants exclusive district rights before committing inventory.",
  ],
  distributorNeeds: [
    "Joint market visits in the first 30 days.",
    "Hindi-first collateral and WhatsApp-ready product sheets.",
    "Faster spare-part commitments for service-heavy accounts.",
    "Initial credit terms for first stocking order.",
  ],
  actionQueue: [
    {
      title: "Share revised margin sheet with Lucknow shortlist",
      owner: "Sales Ops",
      deadline: "Today",
      reason: "Three positive replies mentioned pricing clarity as the only blocker.",
      priority: "High",
    },
    {
      title: "Book product demo for Pune service-led distributor",
      owner: "Regional Lead",
      deadline: "Tomorrow",
      reason: "Strong buying signal after meeting note referenced ready warehouse space.",
      priority: "High",
    },
    {
      title: "Send launch collateral pack to Indore prospects",
      owner: "Marketing",
      deadline: "2 days",
      reason: "Distributor needs cluster shows repeated demand for local-language assets.",
      priority: "Medium",
    },
  ],
  meetings: [
    {
      title: "Regional stocking discussion",
      account: "Sharma Agro Links",
      summary:
        "Distributor is open to trial inventory if Manthan can support the first two dealer activations with a field representative.",
      nextStep: "Send onboarding pack and draft rollout plan by Monday.",
      urgency: "High",
      buyingSignal: true,
    },
    {
      title: "Credit and territory review",
      account: "Madhav Trade House",
      summary:
        "Conversation was constructive, but they want tighter clarity on district rights and an initial credit window before moving forward.",
      nextStep: "Share revised commercial terms and call back in three days.",
      urgency: "Medium",
      buyingSignal: false,
    },
    {
      title: "Service support checkpoint",
      account: "Prime Retail Equipments",
      summary:
        "The buyer likes the catalog depth and sees demand from premium kitchens, but raised concern about after-sales turnaround.",
      nextStep: "Route service SLA note and introduce support lead.",
      urgency: "Medium",
      buyingSignal: true,
    },
  ],
  signalInsights: [
    {
      title: "Momentum is building in Lucknow",
      account: "Sharma Agro Links",
      signalType: "Buying signal",
      sentiment: "Positive",
      evidence:
        "The note says they are open to trial inventory and want rollout support immediately.",
      recommendation: "Send the onboarding pack and lock the first activation plan quickly.",
    },
    {
      title: "Territory clarity is the unlock",
      account: "Madhav Trade House",
      signalType: "Territory friction",
      sentiment: "Concerned",
      evidence:
        "The meeting note asks for district-right clarity before moving the discussion forward.",
      recommendation: "Share commercial and territory terms before the next callback.",
    },
    {
      title: "Service confidence is gating conversion",
      account: "Prime Retail Equipments",
      signalType: "Support dependency",
      sentiment: "Concerned",
      evidence:
        "The buyer likes demand potential but raised after-sales turnaround as a deciding factor.",
      recommendation: "Route the support lead and send the service SLA note in the next touch.",
    },
  ],
};
