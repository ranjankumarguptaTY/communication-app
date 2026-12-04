# Requirements alignment

Checked against `Communication_Portal_Requirements_for_Approval(1).docx` (Dec 2, 2026) and the
screen mock-ups in `Communication Portal Screens(2).html` (student portal and admin portal).

Status: **Done** = built as described. **Partly** = built, with a gap. **Missing** = not built.

## Part A: Student portal

| Ref | Requirement | Status | Notes |
|---|---|---|---|
| A1 | Two courses: Placement and IELTS; the course decides what a student can open | Done | Students pick one or more courses when they register; each is an enrollment the organisation approves (Course approvals screen). Until then course screens show "Pending approval"; a student with several courses picks one after sign-in and can switch. |
| A1 | Later courses (e.g. German) added the same way, without a new portal | Done | Courses are data: Admin console -> Courses turns each feature on or off per course (practice, tests, HR interview, group discussion, RCI certificate, each IELTS section), with an optional limit per day, week, month or in all, and picks the question pools. The student menu, home and tabs show only what the active course gives; the API enforces the same grants and limits. Question "Used for" takes any course key. |
| A1 | Mock-up sign-in uses Student ID + password | Partly | Students sign in with email. Student ID sign-in is not built. |
| A2 | Communication practice: Listening, Speaking, Reading, Writing, Grammar and verbal MCQs | Done | Modules come from the admin catalogue. Loading the Verbal Aptitude modules (without Soft Skills and Resume Building) is content work. |
| A2 | IELTS Test Prep: Listening, Reading, Writing, Speaking | Done | Its own section with the four parts, practised on questions marked for the IELTS pool. Which sections a course gives (and how many answers per period) is set per course; by default Placement gets listening and reading, IELTS all four. 16 starter questions ship with the app (5 listening with scripts read aloud, 5 reading on one academic passage, 3 writing, 3 speaking); admins edit or add to them in the question bank. |
| A2 | IELTS Writing and Speaking get an estimated band score 0-9 | Done | Every IELTS answer gets a band; each section shows an estimate from the latest 10 answers (after 3), and an overall band once all four have one. Listening and reading use the official raw-score tables. The bands only become real once an AI key works. |
| A2 | Interview Prep: AI HR interview (resume and role) | Done | Rebuilt: the student types the role, can paste a job description, resume optional. |
| A2 | Interview Prep: AI Group Discussion | Done | Three AI participants and a moderator. |
| A2 | Every answer scored by AI the moment the student finishes, with the reason | Partly | Built and instant, but no AI service works yet (TF key rejected, no Claude key), so speaking and writing get the offline scorer. See `QUESTION_EVALUATION.md`. |
| A2 | Placement students grouped Beginner / Intermediate / Advanced; practice follows the group | Done | Group set from recent results; practice picks easy / medium / hard questions by group. |
| A3 | Test analytics tree: Test -> Question -> Component -> Module -> Area -> Topic | Done | As in the sample screens: opening a test shows its score first ("Continue to components"), then each question right / partly / wrong with the reason; clicking it opens its component, and "Go deeper" continues to module, area and topic. Every component, module, area and topic row has "Take a test", which starts a new practice test on just that part. |
| A3 | The tree covers every pillar and course | Done | "Results from" switches between Tests, Practice, IELTS prep and Interview prep (each HR interview question and each group discussion is a row). |
| A4 | Name and login, course, pass-out year, branch, batch | Done | |
| A4 | Group and its history | Done | `level_history` kept on each student. |
| A4 | Scores in every test, skill, module and topic | Done | One row per graded question (`item_results`). |

## Part B: Admin

| Requirement | Status | Notes |
|---|---|---|
| Performance tree: Pass-out year -> Branch -> Batch -> Student, rolling up, click down | Done | |
| Test analytics tree, admin view, for any student, batch, branch or pass-out year | Done | Same tree as students, with filters. |
| Figures in the performance tree: average, attempted, completion rate, group counts | Done | |
| Same figures in the test analytics tree | Done | Each row also shows level-group counts, and for an assigned test the completion rate (students who submitted / students it was assigned to). |
| Both trees cover every pillar and course | Done | The performance tree adds practice accuracy, interview prep average and the estimated IELTS band at every level. |
| Admin analytics by course: overall, by branch, batch, pass-out year and for each student | Done | Performance page: "Group by" year / branch / batch / student, and a course filter (All courses or any course, read from the courses collection, so a new course appears by itself). Every result records its course. A student's card opens "Scores by course": all courses together, then each course they are enrolled in. Test analytics has the same course filter. Assigned tests now belong to a course chosen in the test builder. |

## Built but not in the requirements

These exist in the app but the document does not mention them. They need a keep / hide decision.

| Feature | Note |
|---|---|
| RCI score (0-1200) and verifiable certificates | 50% communication, 50% placement readiness. |
| Module tests that unlock at 80% practice accuracy | The document only says practice follows the group. |
| Dictionary | |
| Self-made practice tests | |
| Paid plans | Already parked (`BILLING_ENABLED=false`). |

## Suggested order to close the gaps

1. A working AI key (TF or Claude), so every answer gets a real AI score with its reason.
2. Grow the IELTS pool beyond the 16 starter questions (recorded listening parts, more passages, Writing Task 1 charts).
3. Student ID sign-in, if the mock-up is the agreed design.
4. Decide on the extras above.
5. Joining another organisation (hidden for now): a "join organisation" screen that creates enrollments in that organisation, approved by its admins.
