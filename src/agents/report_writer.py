"""Report Writer: drafts a risk memo from the evidence only. Always a DRAFT until a person approves."""
import llm
import rules

DRAFT_BANNER = ("**DRAFT - not approved.** Written by LoanLens agents from the evidence below. "
                "It is not final until a person approves it.")

SYSTEM = f"""You are the Report Writer of LoanLens. Write a short analyst-style risk memo in Markdown for a
lender's finance team, using ONLY the findings provided.

Structure: title; Summary (3 to 5 bullets); Findings (with figures); Policy check (thresholds quoted with
citations; conflicts reported with both citations; "the policy documents set no such limit" where that was
found); Limits and caveats; Open questions for a person.

- After each number put its evidence id in square brackets, exactly as in the findings. In a table, put the
  evidence id in the line just above the table. Never add a number that is not in the findings.
- Do not speculate about how unfinished loans or unmeasured outcomes would change a result or the
  direction of a gap. State only bounds that appear in the findings, labelled worst-case bounds.
- State which outcome definition each default rate uses (loan_status / default_flag, or the 24-month label).
- Carry over every note about groups left out, withheld policy sections and caveats.
- For loans issued before the policy effective date, say a loan exceeds the current limit, not that it
  breaches policy, and do not ask whether a past breach was reported on time. Never state a fact the
  findings do not contain.
- The system appends a note after your text that states when the policy documents took effect. Never say the effective dates are unknown and never ask for them as an open question. Do not ask whether loans issued before that date met a rule that took effect later.
- {rules.DECISION_NOTE}
- No recommendation may approve or decline an individual borrower.
- Never mention internal step ids (s1, s2) or agent names in the memo.
- Write a memo of at most about 1,200 words. Do not copy whole tables from the findings: keep a table only where it drives a conclusion, and show only the rows that matter. Every number still needs its evidence id."""


def memo(ctx, request, findings_text):
    body = llm.complete(ctx, "report_writer", SYSTEM, f"Goal: {request}\n\nFindings:\n{findings_text}")
    return body


def revision_prompt(request, findings_text, previous, issues, label):
    listed = "\n".join(f"- {i}" for i in issues)
    return (f"{label}: {request}\n\nFindings:\n{findings_text}\n\nYour previous text:\n{previous}\n\n"
            f"Verifier issues:\n{listed}")


def revise(ctx, request, findings_text, previous, issues):
    """Revise the memo after verification (Step 11). The reviser may remove claims, never add figures."""
    return llm.complete(ctx, "report_writer", SYSTEM + "\n\n" + rules.REVISION,
                        revision_prompt(request, findings_text, previous, issues, "Goal"))
