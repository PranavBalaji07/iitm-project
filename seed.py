"""Optional demo data (never run automatically).

    python seed.py            # adds demo data to the configured database
    python seed.py --reset    # drops all tables first (DESTRUCTIVE)

Creates: 3 courses, 4 exams in different states, rubrics, 3 approved examiners
+ 1 pending, 10 students, slots, bookings and some evaluations.
All demo accounts use the password  Passw0rd!
"""
import sys
from datetime import datetime, time, timedelta

from app import clock, create_app, services
from app.extensions import db
from app.models import (
    Course, Examination, ExaminationExaminer, ExaminationSlot, ExaminerProfile,
    Rubric, StudentProfile, User,
)

PASSWORD = "Passw0rd!"


def make_user(username, role, profile):
    user = User(username=username, email="%s@example.com" % username, role=role)
    user.set_password(PASSWORD)
    if role == "student":
        user.student_profile = profile
    else:
        user.examiner_profile = profile
    db.session.add(user)
    return user


def add_rubric(exam, items):
    for name, marks, weight in items:
        db.session.add(Rubric(examination=exam, criterion_name=name, max_marks=marks, weightage=weight))


def run():
    if Course.query.first():
        print("Demo data already present; use --reset to start over.")
        return
    now = clock.now()
    courses = [
        Course(course_code="CS101", course_name="Introduction to Programming", department="CS", credits=4),
        Course(course_code="EE201", course_name="Digital Electronics", department="EE", credits=3),
        Course(course_code="ME301", course_name="Thermodynamics", department="ME", credits=3),
    ]
    db.session.add_all(courses)

    examiners = []
    for i, name in enumerate(["Dr. Meera Rao", "Prof. Arjun Nair", "Dr. Lina Gomez"], 1):
        p = ExaminerProfile(full_name=name, employee_id="EMP%03d" % i, department="CS",
                            designation="Professor", status="Approved", approved_at=now)
        make_user("examiner%d" % i, "examiner", p)
        examiners.append(p)
    pending = ExaminerProfile(full_name="Dr. Pending Person", employee_id="EMP099",
                              department="EE", status="Pending")
    make_user("examiner_pending", "examiner", pending)

    students = []
    for i in range(1, 11):
        s = StudentProfile(full_name="Student %02d" % i, roll_number="STU%03d" % i,
                           department="CS", program="Year 2")
        make_user("student%d" % i, "student", s)
        students.append(s)
    db.session.flush()

    def exam(course, name, kind, status, w, **flags):
        e = Examination(course=course, name=name, exam_type=kind, duration_minutes=30,
                        max_marks=100, slot_creation_start=w[0], slot_creation_end=w[1],
                        booking_start=w[2], booking_end=w[3], status=status,
                        venue="Lab 1", instructions="Bring your student ID.", **flags)
        db.session.add(e)
        return e

    d = timedelta
    # 1) Draft: timeline in the future
    draft = exam(courses[2], "Thermo Viva (draft)", "Viva", "Draft",
                 (now + d(days=5), now + d(days=8), now + d(days=8), now + d(days=15)))
    # 2) Slot creation open now
    slotting = exam(courses[1], "Digital Electronics Practical", "Practical", "Slot Creation",
                    (now - d(days=1), now + d(days=2), now + d(days=2), now + d(days=9)),
                    slot_creation_enabled=True)
    # 3) Booking open now
    booking = exam(courses[0], "Programming Project Demo", "Project Demo", "Booking Open",
                   (now - d(days=8), now - d(days=3), now - d(days=1), now + d(days=7)),
                   booking_enabled=True)
    # 4) Completed with published results (past slots)
    done = exam(courses[0], "Programming Viva (past)", "Viva", "Completed",
                (now - d(days=30), now - d(days=25), now - d(days=24), now - d(days=15)),
                results_published=True)
    db.session.flush()
    for e in (draft, slotting, booking, done):
        add_rubric(e, [("Knowledge", 50, 50), ("Problem solving", 30, 30), ("Communication", 20, 20)])
        for ex in examiners[:2]:
            db.session.add(ExaminationExaminer(examination=e, examiner=ex))
    db.session.commit()

    def slot(e, ex, day_offset, hour, cap):
        day = (now + d(days=day_offset)).date()
        s = ExaminationSlot(examination=e, examiner=ex, date=day, start_time=time(hour, 0),
                            end_time=time(hour + 1, 0), capacity=cap, available_seats=cap)
        db.session.add(s)
        db.session.commit()
        return s

    # Slots + bookings for the booking-open exam
    open_slots = [slot(booking, examiners[0], 3, 10, 3), slot(booking, examiners[1], 3, 14, 2),
                  slot(booking, examiners[0], 4, 10, 2)]
    for st, sl in zip(students[:4], [open_slots[0], open_slots[0], open_slots[1], open_slots[1]]):
        services.book_slot(st, sl.id)
    slot(slotting, examiners[1], 5, 11, 4)

    # Past exam: slots in the past, evaluated, results published
    past_slot = ExaminationSlot(examination=done, examiner=examiners[0], date=(now - d(days=20)).date(),
                                start_time=time(10, 0), end_time=time(11, 0), capacity=5,
                                available_seats=5)
    db.session.add(past_slot)
    db.session.commit()
    # Historical bookings are inserted directly (booking is closed for this exam).
    from app.models import Booking
    for st in students[4:7]:
        db.session.add(Booking(student_id=st.id, slot_id=past_slot.id, examination_id=done.id,
                               booking_date=now - d(days=24)))
        past_slot.available_seats -= 1
    done.results_published = False  # evaluations are locked once published
    db.session.commit()
    for n, b in enumerate(Booking.query.filter_by(slot_id=past_slot.id).all()):
        scores = {r.id: (round(r.max_marks * (0.9 - 0.1 * n), 1), "") for r in done.rubrics}
        services.save_evaluation(examiners[0], b, scores, "Solid performance, keep it up.")
    done.results_published = True
    db.session.commit()

    print("Demo data created. Logins (password %s): student1..student10, "
          "examiner1..examiner3, examiner_pending. Admin: see README." % PASSWORD)


if __name__ == "__main__":
    application = create_app()
    with application.app_context():
        if "--reset" in sys.argv:
            db.drop_all()
            db.create_all()
            from app import seed_admin
            seed_admin(application)
        run()
