# Strategic Workforce Planning (SWP) — Functional Requirements
**Functions 1–4 · Consolidated from working session**

This document consolidates all decisions made while scoping and demoing Functions 1–4.
Analytics (a further function) is **not yet defined** — see Open Items at the end.

---

## Master Data

A single master data file (**`master_data.xlsx`**, multiple sheets, for ease of maintenance) drives all dropdowns across every function. It lives in the application's root folder, alongside `Home.py`, and is edited directly in Excel — no code changes needed to update master data.

| Sheet | Columns |
|---|---|
| **Customers** | Customer, Requirement IOU, Requirement Sub IOU |
| **Locations** | Location, Country |
| **PrimaryTechnologies** | Primary Technology |
| **SecondaryTechnologies** | Secondary Technology |
| **Grades** | Grade |
| **ServiceLines** | Service Line |

**To update master data**: edit `master_data.xlsx` directly (add/remove/edit rows in the relevant sheet), save, and restart the application. The file is read once at startup, so changes made while the app is running won't appear until it's restarted.

---

## System Configuration

*(Renamed from "Application Configuration". Now also includes column renaming, moved here from the separate Application Configuration function below — see rationale under Locking rule.)*

**Purpose**: Lets an admin/user control which optional columns are structurally active across the entire application, and set the display name for every column.

**Screen**:
- Three toggles, default **on**: **Service Line**, **Grade**, **Secondary Technology**.
- Every default column name (Customer, Location, Start Date, Primary Technology, Secondary Technology, Service Line, Grade, Demand Count, Rampdown, Release to Other Accounts, Attrition, Gross Demand, Net Demand, EP, BA, Internal, Trainee, Total Supply, Status, Requirement IOU, Requirement Sub IOU, Country), shown pre-filled with its default and editable.

**Effect of toggling a column off**:
- It is removed from the **primary key** and from the **database schema** entirely.
- It no longer appears on **any screen** in Functions 1, 2, or 3.
- It is excluded from the **Summary and Detail views and the Excel export** in Function 4.
- The logic in Functions 1–3 adjusts accordingly — most significantly, if **Service Line** is off, Function 1 no longer branches into multiple service lines; it saves the Demand Count directly as a single row, with no reconciliation step needed.

**Effect of renaming a column**: the new name is reflected everywhere it's used — every screen in Functions 1–4, table headers, and the Function 4 Excel export column headers.

**Resulting dynamic primary key**: `Customer + Location + Start Date + Primary Technology + [Secondary Technology, if enabled] + [Service Line, if enabled] + [Grade, if enabled] + Row Type`

**Locking rule**: System Configuration is a **one-time decision**, saved and locked in a single action — the optional-column toggles and every column name are saved and locked **together, atomically**. Once saved, none of it (toggles or names) can be changed. This is why column renaming now lives here rather than in Application Configuration: it shares the same one-time-lock rule as the toggles, rather than being freely editable.

---

## Application Configuration

**Purpose**: Lets the user create and manage Workforce Plans — each with its own name and date window — and continue working after a plan locks.

**Plans are no longer a single, permanent record.** Multiple Workforce Plans can exist; exactly one is **active** at a time, and Functions 1, 2, 3, and 4 all operate only against the currently active plan. Every data row (`WfpRow`) belongs to a specific plan — the same Customer/Location/Start Date/Technology/Grade/Service Line combination can exist independently in two different plans without colliding.

**Screen behavior**:
- **Plan switcher**: whenever more than one plan exists, a dropdown lists every plan (with its Locked/Unlocked status and which one is currently active), letting the user switch the active plan at any time — including switching back to a locked plan — without creating a new plan or affecting any plan's data.
- **No plan exists yet**: the screen prompts for the first Workforce Plan's name and Start/End Date window.
- **Active plan exists and is unlocked**: its name and window can be edited freely.
- **Active plan is locked**: its details display read-only, and a **"Create new plan"** form appears. Creating a new plan deactivates the old one (which keeps its own data and locked status untouched, just no longer active) and makes the new plan active for all further work in Functions 1–4.
- **Plan history**: a list of every plan ever created, showing its window and Active/Inactive + Locked/Unlocked status.

**Locking rule**: a plan stays **editable** — name and date window can be changed freely — **until a WFP is generated for it** (Function 4's "Generate WFP" run at least once). From that point on, that specific plan's name and window are **locked permanently**, but a new plan can then be created and becomes the active plan.

---

## Data Model

### Primary key (8 fields, scoped within a plan)
`Customer + Location + Start Date + Primary Technology + Secondary Technology + Service Line + Grade + Row Type`

Every row also belongs to a specific **Workforce Plan** (see Application Configuration) — the same key can exist independently in two different plans; plan membership is effectively an additional, outermost scoping dimension rather than part of the business key itself, since Functions 1–4 only ever operate within one active plan at a time.

**Configurable**: Secondary Technology, Service Line, and Grade are each controlled by System Configuration — when toggled off, that field drops out of the key (and the schema) entirely. See the System Configuration section above.

**Row Type** was added specifically to resolve duplicate keys: a Function 1 row and a Function 3 row can share identical Customer/Location/Start Date/Primary Tech/Secondary Tech/Service Line/Grade values (this is expected — see the Function 3 note below), so Row Type is what keeps them as distinct, independently addressable rows rather than colliding on the same key.
- `Demand Row` — created via Function 1
- `Rampdown Row` — created via Function 3

### Full row schema

| Column | Source | Type | Rule |
|---|---|---|---|
| Customer | Function 1 | Key | Planner-selected, from master data |
| Location | Function 1 | Key | Planner-selected, from master data |
| Start Date | Function 1 | Key | Planner-selected (calendar) |
| Primary Technology | Function 1 | Key | Planner-selected, from master data |
| Secondary Technology | Function 1 | Key (configurable) | Planner-selected, from master data. Hidden entirely if disabled in System Configuration |
| Service Line | Function 1 | Key (configurable) | Planner-selected, from master data. Hidden entirely if disabled in System Configuration |
| Grade | Function 1 | Key (configurable) | Planner-selected, from master data. Hidden entirely if disabled in System Configuration |
| Row Type | Function 1 / Function 3 | Key | `Demand Row` (Function 1) or `Rampdown Row` (Function 3) |
| Country | Function 1 | Attribute | Auto-populated from Location (not part of key) |
| Requirement IOU | Function 1 / Function 2 / Function 3 | Attribute | Non-editable, auto-populated from the Customer List once Customer is selected (not part of key) |
| Requirement Sub IOU | Function 1 / Function 2 / Function 3 | Attribute | Non-editable, auto-populated from the Customer List once Customer is selected (not part of key) |
| Demand Count | Function 1 | Attribute | Planner-entered per Service Line; 0 on Function 3-created rows |
| Rampdown | Function 3 | Attribute | Default 0; planner-entered via Function 3 |
| Release to Other Accounts | Function 3 | Attribute | Default 0; planner-entered via Function 3 |
| Attrition | Function 3 | Attribute | Default 0; planner-entered via Function 3 |
| Gross Demand | Derived | — | = Demand Count + Release to Other Accounts + Attrition |
| Net Demand | Derived | — | = Demand Count − Rampdown |
| EP | Function 2 | Attribute | Planner-entered; 0 on Function 3-created rows |
| BA | Function 2 | Attribute | Planner-entered; 0 on Function 3-created rows |
| Internal | Function 2 / derived | Attribute | Planner-entered via Function 2; on Function 3-created rows, = Release to Other Accounts + Attrition |
| Trainee | Function 2 | Attribute | Planner-entered; 0 on Function 3-created rows |
| Total Supply | Derived | — | = EP + BA + Internal + Trainee |
| Status | Derived | — | **Match** if Total Supply = Gross Demand, else **Mismatch** |

**Note on duplicate keys (resolved)**: Function 3 always inserts new rows and never updates existing ones, so a Function 1 row and a Function 3 row can share identical Customer/Location/Start Date/Primary Tech/Secondary Tech/Service Line/Grade values. This previously meant two distinct rows could collide on the same key. **Row Type now resolves this** — it's part of the primary key, so a `Demand Row` and a `Rampdown Row` with otherwise-identical values are two separate, valid rows. Reporting/Analytics must still aggregate across both when reporting overall figures for a given business context.

---

## Function 1: Demand Entry & WFP Generation

**Purpose**: Planner enters new demand.

**Flow (progressive disclosure — each step appears once the prior step is complete)**:

1. **Customer** — dropdown, from master Customer List. Once selected, **Requirement IOU** and **Requirement Sub IOU** display as non-editable fields, populated from the Customer List.
2. **Location** (dropdown, master data) **+ Start Date** (calendar picker, constrained to the Workforce Plan's Start Date–End Date window set in Application Configuration). Once both are set, **Country** auto-populates from the Location→Country master mapping (read-only field).
3. **Primary Technology** (dropdown, master data) **+ Demand Count** (numeric entry). **Secondary Technology** and **Grade** also appear here as dropdowns — but only if enabled in System Configuration. **Secondary Technology remains optional even when enabled** — it can be left blank; Grade, if enabled, is required.
4. **Service Lines** — *only if Service Line is enabled in System Configuration.* Planner selects a Service Line (dropdown, master data) and enters a Requirement Count, then clicks Add. Repeatable — planner can add as many Service Line + Requirement Count pairs as needed. **Duplicate Service Lines are not allowed within a single entry session** — attempting to add a Service Line already in the current list is blocked, with a message directing the planner to edit the existing entry instead. Already-added rows can be **edited inline** (both the Requirement Count and the Service Line itself can be changed) or removed.

**If Service Line is disabled**: step 4 does not appear. The Demand Count entered in step 3 is saved directly as **one single row** — there is no branching and no reconciliation step, since there's nothing to sum against.

**Validation** *(only applies when Service Line is enabled)*: The sum of all Requirement Counts entered across Service Lines **must equal** the Demand Count entered in step 3.

**On save**: 
- **With Service Line enabled**: for each Service Line + Requirement Count pair, the system checks whether a `Demand Row` already exists for that exact key (Customer/Location/Start Date/Primary Tech/Secondary Tech (if enabled)/Service Line/Grade (if enabled)). **If it exists, the save is blocked as a new insert — instead, the existing row's Demand Count is edited** to the newly entered value. Only genuinely new keys create a new row.
- **With Service Line disabled**: the same duplicate check applies to the single row for that key — a duplicate edits the existing row's Demand Count rather than creating a second row.

---

## Function 2: Create Supply Plan for the Demand Entered

**Purpose**: Planner allocates supply against demand already captured in Function 1.

**Mismatch alert on page load**: as soon as this screen appears (regardless of what Customer/Location/Start Date is subsequently selected), the system checks all `Demand Row` entries across the whole system for Mismatch status. If any exist, a banner tells the planner how many demand lines need review, and states that either the Supply Plan or the Demand Plan needs correcting.

**Flow**:

1. **Customer** — dropdown, limited to customers that have captured demand. Once selected, **Requirement IOU** and **Requirement Sub IOU** display as non-editable fields, populated from the Customer List.
2. **Location** — dropdown, limited to locations with captured demand for the selected customer.
3. **Start Date** — dropdown, limited to dates with captured demand for the selected customer + location.
4. Once all three are selected, display rows for the captured demand under that Customer/Location/Start Date combination — **one row per Service Line** if Service Line is enabled, or **a single row** for the combination if Service Line is disabled — with columns:
   - Service Line (read-only) — *only shown if enabled*
   - Demand (read-only, from the existing row's Gross Demand)
   - **EP, BA, Internal, Trainee** — editable numeric inputs
   - **Sum** — computed live = EP + BA + Internal + Trainee
   - **Status** — **Match** if Sum = Gross Demand, else **Mismatch**

**Design note**: The cascading selection deliberately stops at Customer/Location/Start Date (not down to Primary Technology/Grade/Service Line) for simplicity. All rows matching that Customer/Location/Start Date are brought back — one row displayed per matching key — and the planner updates supply on each.

**Save behavior**: Function 2 **only updates existing rows**, located by the full primary key (which now includes Row Type). Since Function 2 is meant to fill in supply against demand, it should locate rows where **Row Type = `Demand Row`**. It never creates new rows. **If a planner attempts to enter supply against a key with no existing `Demand Row`, this must be blocked** — the planner cannot proceed with that entry.

---

## Function 3: Create Rampdown and Attrition

**Purpose**: Record rampdown, release-to-other-accounts, and attrition, which generate their own "Internal" supply.

**Flow** (same first three steps as Function 1, one field difference in step 3):

1. **Customer** — dropdown, master data. Once selected, **Requirement IOU** and **Requirement Sub IOU** display as non-editable fields, populated from the Customer List.
2. **Location** (dropdown) **+ Start Date** (calendar, constrained to the Workforce Plan window from Application Configuration). Country auto-populates.
3. **Primary Technology** (dropdown) — **Secondary Technology** and **Grade** also appear here, but only if enabled in System Configuration. **Secondary Technology remains optional even when enabled.**
4. **Service Lines** — *only if Service Line is enabled.* Planner selects a Service Line and enters **Rampdown, Release to Other Accounts, and Attrition** (three numeric fields) for that line, then clicks Add. Repeatable, with inline edit/remove, same mechanism as Function 1.

**If Service Line is disabled**: step 4 does not appear; the Rampdown/Release/Attrition fields are captured once, directly in step 3, and saved as a single row.

**On save**: 
- **With Service Line enabled**: each Service Line entered creates **one new database row**, with **Row Type set to `Rampdown Row`** (never an update — this is always an insert, even if a row with an identical key already exists as a `Demand Row` from Function 1 or another `Rampdown Row` from a prior Function 3 entry; Row Type keeps these as distinct valid rows). Demand Count on these rows is always 0.
- **With Service Line disabled**: **one row** is created directly, with **Row Type set to `Rampdown Row`**, Demand Count 0.

**Derived values on these rows**:
- Internal = Release to Other Accounts + Attrition
- Gross Demand = 0 + Release to Other Accounts + Attrition
- Net Demand = 0 − Rampdown
- Total Supply = EP(0) + BA(0) + Internal + Trainee(0) = Internal
- Status = Match/Mismatch (in practice, these rows always compute to Match, since Total Supply and Gross Demand are both structurally equal to Release + Attrition)

---

## Function 4: Generate WFP

**Purpose**: Read-only validation and export.

**Flow**:

1. Planner clicks **Generate WFP**.
2. The system checks all records (across Functions 1, 2, and 3) and counts rows where Status = Mismatch.
3. Displays an **error summary banner**: mismatch count out of total records (visually flagged — red if any mismatches, green if none). **This check is purely informational** — it does not lock or block further edits; planners can return to Function 2 or 3 to correct mismatches.
4. Two view buttons:
   - **Summary** — Customer-wise aggregation: sum of Demand Count, Net Demand, Gross Demand, and Total Supply (labeled "Gross Supply" in the UI) per Customer, **summing `Demand Row` and `Rampdown Row` entries together** into one figure per customer. **On-screen only — not included in the export.**
   - **Detail** — line-by-line view of every record, all columns **applicable per System Configuration** (Service Line, Grade, and Secondary Technology columns appear only if enabled). **Requirement IOU and Requirement Sub IOU are shown immediately after Customer.** Numeric columns are center-aligned. Dates display as `dd-mmm-yy`. Mismatched rows are visually highlighted.
5. **Download WFP button** — labeled **"Download `<Workforce Plan name>`.xlsx"** using the plan name set in Application Configuration (special characters sanitized for the actual filename). Appears **only when zero mismatches exist**. Produces a downloadable **Excel (.xlsx)** file containing the **Detail records only** (all columns from the data model **except Row Type**, and excluding any of Service Line/Grade/Secondary Technology that are disabled in System Configuration, but **including Requirement IOU and Requirement Sub IOU**), on a single sheet. `Demand Row` and `Rampdown Row` entries are **not aggregated together** — each remains its own row in the export, so the end user can pivot, filter, or group them however they need in Excel.

---

## Display and Formatting (app-wide)

- **Active plan indicator**: Functions 1–4 each show a banner directly under the page header stating the active Workforce Plan's name and whether it's Active/unlocked or Locked — so which plan a screen is operating against is never ambiguous, independent of the sidebar.
- **Font size**: increased across the whole application for readability.
- **Numeric values**: center-aligned wherever displayed — both in data-entry number fields and in numeric table columns (Function 4's Summary and Detail views).
- **Date display format**: `dd-mmm-yy` (e.g. `05-Aug-26`) is used everywhere a date is shown read-only — the plan window in the sidebar and Application Configuration, Function 2's Start Date dropdown, and Function 4's Detail view and export. The interactive date-picker controls in Functions 1 and 3 use their standard picker format, since the underlying date-picker component doesn't support a custom `dd-mmm-yy` display for the input control itself.

---

## Open Items (not yet resolved)

- **Analytics** — deferred; will be scoped in a later session.
- **Function 3 parity** — the duplicate-Service-Line check and inline-edit capability were added to Function 1 only (the request specifically referenced "entering Demand"). Function 3's Rampdown/Attrition entry list doesn't have the same duplicate-check or inline-edit behavior yet — confirm if it should.

**Resolved**: EP and BA are kept as-is (no full names needed) throughout the application.
- **Master data file structure** — exact sheet layout, columns, and maintenance process for the single master data file not yet defined.
- **Function numbering history** — for reference, functions were renumbered several times during scoping; the table above reflects the final agreed numbering (1: Demand Entry & WFP Generation, 2: Create Supply Plan for the Demand Entered, 3: Create Rampdown and Attrition, 4: Generate WFP).

---

## Function Summary Table

| # | Function | Creates or Updates Rows | Key Screens/Elements |
|---|---|---|---|
| — | System Configuration | N/A (configuration only) | Service Line/Grade/Secondary Technology toggles **plus** column renaming, saved and locked together in one one-time action |
| — | Application Configuration | N/A (configuration only) | Create/manage Workforce Plans (name + Start/End Date window); active plan editable until Generate WFP is first run for it, then locked — a new plan can be created afterward |
| 1 | Demand Entry & WFP Generation | Creates new keys; edits (does not duplicate) existing keys | Customer → Location/Date (bounded by plan window) → Tech/Grade/Demand → Service Lines (add/edit), all conditional per System Configuration |
| 2 | Create Supply Plan for the Demand Entered | Updates only | Customer → Location → Start Date → EP/BA/Internal/Trainee grid → Match/Mismatch |
| 3 | Create Rampdown and Attrition | Creates (always new rows) | Customer → Location/Date → Tech/Grade → Service Lines with Rampdown/Release/Attrition |
| 4 | Generate WFP | Read-only (no row changes) | Generate button → error banner → Summary/Detail views → conditional Excel download |
