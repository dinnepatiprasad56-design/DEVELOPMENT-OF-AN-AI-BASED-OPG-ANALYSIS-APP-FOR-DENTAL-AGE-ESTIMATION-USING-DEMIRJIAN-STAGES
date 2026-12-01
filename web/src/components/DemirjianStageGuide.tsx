import React from "react";

const DEMIRJIAN_STAGES_GUIDE = [
  {
    stage: "A",
    title: "Initial Calcification",
    summary: "Beginning of calcification seen at the superior level of the crypt as isolated cusp tips without fusion.",
    crownPath: "M24 20 L27 25 L21 25 Z M36 20 L39 25 L33 25 Z",
  },
  {
    stage: "B",
    title: "Cusp Fusion",
    summary: "Fusion of calcified points forming one or more cusps outlining the occlusal surface.",
    crownPath: "M19 26 Q30 16 41 26 L36 28 Q30 22 24 28 Z",
  },
  {
    stage: "C",
    title: "Enamel Complete",
    summary: "Enamel formation of occlusal surface complete; dentin deposition begins; curved pulp chamber border.",
    crownPath: "M17 28 Q30 13 43 28 L41 34 Q30 27 19 34 Z",
  },
  {
    stage: "D",
    title: "Crown Complete",
    summary: "Crown formation completed down to the cemento-enamel junction; initial root spicule formation begins.",
    crownPath: "M16 28 Q30 12 44 28 L42 40 L37 39 L30 31 L23 39 L18 40 Z",
  },
  {
    stage: "E",
    title: "Early Root & Bifurcation",
    summary: "Walls of pulp chamber form straight lines; radicular bifurcation visible; root length < crown height.",
    crownPath: "M16 27 Q30 11 44 27 L42 48 L36 48 L33 38 L27 38 L24 48 L18 48 Z",
  },
  {
    stage: "F",
    title: "Root >= Crown (Funnel Apex)",
    summary: "Root length equals or exceeds crown height; canal walls form an isosceles triangle with funnel-shaped apex.",
    crownPath: "M16 25 Q30 10 44 25 L41 56 L36 56 L32 39 L28 39 L24 56 L19 56 Z",
  },
  {
    stage: "G",
    title: "Parallel Walls (Open Apex)",
    summary: "Walls of the root canal are parallel, while the apical end remains partially open.",
    crownPath: "M16 24 Q30 9 44 24 L40 64 L36 64 L32 39 L28 39 L24 64 L20 64 Z",
  },
  {
    stage: "H",
    title: "Apex Closed",
    summary: "Apical end of root canal completely closed with uniform periodontal membrane space around the root.",
    crownPath: "M16 24 Q30 9 44 24 L39 66 Q37 68 35 66 L32 39 L28 39 L25 66 Q23 68 21 66 Z",
  },
];

export const DemirjianStageGuide: React.FC = () => {
  return (
    <div className="space-y-8">
      {/* Figure 1: Demirjian Method Workflow */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <span className="text-xs font-semibold uppercase tracking-wider text-[#2563EB]">
              Figure 1 — Methodology Architecture
            </span>
            <h3 className="text-lg font-bold text-slate-900">
              Demirjian 7-Tooth Method for Dental Age Estimation
            </h3>
          </div>
          <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-medium text-[#1E40AF]">
            FDI 31 – 37 (Mandibular Left)
          </span>
        </div>
        <div className="grid gap-3 md:grid-cols-5">
          {[
            { step: "1. OPG Input", desc: "Panoramic dental radiograph validated & enhanced via CLAHE." },
            { step: "2. Mandibular ROI", desc: "Extract 7 permanent left mandibular teeth: I1, I2, C, PM1, PM2, M1, M2." },
            { step: "3. Stage Grading", desc: "Classify each tooth into developmental stages 0, A–H." },
            { step: "4. Maturity Score", desc: "Apply sex-specific Demirjian weights and sum to 0–100 score." },
            { step: "5. Age Conversion", desc: "Map maturity score onto sex-specific dental age curve (3–16 yrs)." },
          ].map((item) => (
            <div key={item.step} className="rounded-lg border border-blue-100 bg-blue-50/40 p-3">
              <div className="text-sm font-bold text-[#1E40AF]">{item.step}</div>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">{item.desc}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Figure 2: Method of Determining Dental Growth Stages */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4">
          <span className="text-xs font-semibold uppercase tracking-wider text-[#2563EB]">
            Figure 2 — Developmental Criteria
          </span>
          <h3 className="text-lg font-bold text-slate-900">
            Method of Determining Dental Growth Stages (Stages A – H)
          </h3>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {DEMIRJIAN_STAGES_GUIDE.map((item) => (
            <div key={item.stage} className="rounded-lg border border-slate-200 bg-[#F9FAFB] p-4">
              <div className="flex items-center justify-between">
                <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-[#2563EB] text-sm font-bold text-white">
                  {item.stage}
                </span>
                <svg viewBox="0 0 60 76" className="h-14 w-12 rounded bg-slate-900 p-1">
                  <path d={item.crownPath} fill="#E2E8F0" stroke="#60A5FA" strokeWidth="1.5" />
                </svg>
              </div>
              <h4 className="mt-3 text-sm font-bold text-slate-900">{item.title}</h4>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">{item.summary}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
