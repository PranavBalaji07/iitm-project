# Demo script

Start fresh: `rm -f instance/exam_management.db && python app.py` → <http://127.0.0.1:5000>.
(Use two browsers/private windows to be logged in as several roles at once.)

## 1. Admin prepares an examination
1. Log in as **admin / Admin@123**.
2. **Courses → New course**: code `CS500`, name `Advanced Algorithms`.
3. **Examinations → New examination**: pick the course, type *Viva*, duration `30`, max marks `100`.
   Timeline (relative to the current time): slot creation start = 1 hour ago, slot creation end = +1 day,
   booking start = +1 day, booking end = +7 days.
   *Try an invalid order first to see the timeline validation.*
4. On the exam page click **Add criterion** three times: Knowledge 50 / 50 %, Problem solving 30 / 30 %, Communication 20 / 20 %.
   (A 4th criterion would be rejected: totals can't exceed 100 marks / 100 %.)

## 2. Examiner registers and is approved
5. Log out. **Register as examiner** (e.g. `prof1`, employee ID `E100`). Log in → "Pending approval" page only.
6. Log in as admin → **Examiners** → **Approve** `prof1`.
7. Admin → Examination → **Assign** → tick `prof1`.
8. Admin → Examination → **Open slot creation** (also try **Advance status**).

## 3. Examiner creates slots
9. Log in as `prof1` → dashboard shows the exam and "Open until …" → **Create slot** tomorrow 10:00–11:00, capacity `1`,
   and another 14:00–15:00 capacity `2`. (An overlapping slot or a 10-minute slot is rejected with an explanation.)

## 4. Booking opens
10. Admin → Examination → **Edit** and move the timeline so the windows are consecutive and booking has started:
    slot creation = 3 days ago → 2 days ago, booking start = 1 hour ago, booking end = +7 days. Then **Open booking**
    (this also sets the status to *Booking Open*; both the toggle and the date window must allow booking).
    Back as `prof1`: the slots are now locked (edit/delete hidden) because booking has started.

## 5. Student books, cancels, rebooks
11. Register as student (`stu1`, ID `S001`) and log in → dashboard lists the exam → **Examinations → exam → Book this slot** (capacity-1 slot).
    The slot shows **Full**.
12. Register a second student (`stu2`): the full slot cannot be booked ("Slot is full"); book the 14:00 slot.
13. As `stu1` → **My bookings → Cancel** (confirmation page) → slot reopens → book again.

## 6. Evaluation and results
14. Evaluation opens at the slot start time (`EVALUATION_ALLOWED_FROM=date` opens it at 00:00 of the slot date).
    For an instant demo create a slot that starts later today, or load `python seed.py --reset` (it contains a past exam
    with started slots) and log in as `examiner1` → **Evaluations** → **Evaluate**: enter marks per criterion
    (try exceeding a maximum → rejected) + overall remarks. The evaluation page also shows the scaling formula.
15. As `student5` → **Results**: nothing visible until published.
16. Admin → exam page → **Publish results**. `student5` → **Results** → per-criterion marks, remarks, **PDF scorecard**.

## 7. Admin power tools
17. Admin → **Bookings** → open a booking → **Reschedule** to another slot (seat counters of both slots update).
18. Admin → **Slots** → open a slot → **Change examiner** (only approved, assigned, free examiners are offered).
    Deactivate an examiner with bookings → they are flagged on the dashboard → **Reassign upcoming slots**.
19. Admin → **Audit log** shows Booked / Cancelled / Rescheduled / ExaminerChanged / Evaluated entries; **Search** finds
    students, examiners, exams and bookings by name or ID.
