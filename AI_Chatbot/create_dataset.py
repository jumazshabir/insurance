from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor


DATA = {
    "Life": [
        ("Personal Development", "Personal development improves knowledge, skills, behavior and confidence through reading, practice, reflection and goal setting.", "Why is personal development important?", "It improves confidence, decision-making, relationships and productivity."),
        ("Relationships", "Healthy relationships depend on trust, honesty, respect, empathy and clear communication.", "What makes a relationship healthy?", "Mutual respect, trust, honesty and good communication."),
        ("Career Planning", "Career planning helps a person identify goals, build relevant skills and make informed work decisions.", "How should I plan my career?", "Identify strengths and interests, set realistic goals and develop required skills."),
        ("Financial Planning", "Financial planning includes budgeting, saving, investing and preparing for emergencies.", "Why is financial planning important?", "It helps people control spending and prepare for future needs."),
        ("Well-being", "Mental and emotional well-being depend on sleep, exercise, relationships and stress management.", "How can stress be managed?", "Regular exercise, sleep, relaxation and social support can help."),
        ("Insurance Awareness", "Insurance protects people and families against specified financial risks.", "What does life insurance do?", "It provides financial support to beneficiaries after the insured person dies."),
    ],
    "Motor": [
        ("Electric Motors", "An electric motor converts electrical energy into mechanical energy.", "What is an electric motor?", "A machine that converts electrical energy into mechanical motion."),
        ("AC Motors", "AC motors operate using alternating current and are used in fans, pumps and industrial machines.", "What is an AC motor?", "An electric motor powered by alternating current."),
        ("DC Motors", "DC motors use direct current and are used in robotics, battery equipment and vehicles.", "What is a DC motor?", "A motor that converts direct-current electrical energy into motion."),
        ("Motor Principles", "Magnetic fields interact inside a motor to create torque and rotational movement.", "What makes a motor rotate?", "Interaction of magnetic fields produces rotational torque."),
        ("Motor Maintenance", "Maintenance includes checking bearings, ventilation, connections, vibration and temperature.", "Why can a motor overheat?", "Overload, poor ventilation or mechanical problems can cause overheating."),
        ("Motor Troubleshooting", "Common motor problems include overheating, vibration, noise and starting failure.", "How can motor life be improved?", "Use proper loading, regular maintenance and adequate cooling."),
    ],
    "Travel": [
        ("Travel Basics", "Travel means moving between locations for recreation, work, education or family reasons.", "Why do people travel?", "For relaxation, education, work, adventure and cultural experiences."),
        ("Travel Planning", "Planning includes destinations, transportation, accommodation, documents and a budget.", "Why is travel planning important?", "It reduces unexpected costs and avoids preventable problems."),
        ("Destinations", "Popular destinations differ by culture, climate, landscape and activities.", "What should I consider before choosing a destination?", "Consider weather, budget, safety, visas and personal interests."),
        ("Transportation", "Travelers may use buses, trains, airplanes, ships, bicycles or private cars.", "What is public transportation?", "Shared transport such as buses, trains and metro services."),
        ("Travel Safety", "Travel safety includes protecting documents and belongings and knowing local emergency contacts.", "Why is travel insurance useful?", "It can provide financial protection for covered travel emergencies."),
        ("Travel Budget", "A travel budget covers transport, accommodation, food, activities and emergencies.", "How can I reduce travel costs?", "Plan early, compare options and choose affordable transport and lodging."),
    ],
    "Health": [
        ("Health", "Health includes physical, mental and social well-being.", "How can good health be maintained?", "Eat nutritious food, exercise regularly and sleep adequately."),
        ("Nutrition", "A balanced diet supplies proteins, carbohydrates, fats, vitamins, minerals and water.", "Why is protein important?", "Protein supports tissue maintenance and repair."),
        ("Exercise", "Exercise supports cardiovascular fitness, strength, flexibility and mental well-being.", "What are the benefits of walking?", "Walking can improve fitness and general well-being."),
        ("Sleep", "Sleep supports concentration, memory, emotional regulation and physical recovery.", "Why is sleep important?", "It supports brain function, recovery and immune health."),
        ("Hygiene", "Personal hygiene includes handwashing, dental care and safe food preparation.", "Why should hands be washed?", "Handwashing removes germs and reduces infection transmission."),
        ("Mental Health", "Mental health affects thinking, emotions, behavior and relationships.", "What is stress?", "Stress is the body's response to challenging or demanding situations."),
    ],
    "Cars": [
        ("Car Basics", "A car is a road vehicle used primarily to transport people and goods.", "What is a car?", "A motor vehicle designed for transportation."),
        ("Engine Systems", "Internal-combustion engines convert fuel energy into mechanical energy.", "What does engine oil do?", "It lubricates moving parts and reduces friction."),
        ("Maintenance", "Vehicle maintenance includes oil, tyres, brakes, coolant, lights and filters.", "Why is tyre pressure important?", "Correct pressure supports handling, braking and tyre life."),
        ("Safety Systems", "Cars use ABS, airbags, seat belts and electronic stability systems.", "What is ABS?", "Anti-lock Braking System helps prevent wheel lock during braking."),
        ("Electric and Hybrid Cars", "Electric vehicles use battery-powered motors; hybrids combine multiple power sources.", "What is a hybrid car?", "A car that uses more than one power source."),
        ("Fuel Efficiency", "Fuel efficiency depends on vehicle design, maintenance and driving habits.", "How can mileage improve?", "Maintain tyre pressure, service the vehicle and drive smoothly."),
    ],
}


def create_dataset(output: Path) -> int:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

    style = doc.styles["Normal"]
    style.font.name = "Arial"
    style.font.size = Pt(11)

    title = doc.add_heading("AI CHATBOT KNOWLEDGE DATASET", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle = doc.add_paragraph("30 Sections | 5 Categories | Questions and Answers")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    page_number = 1
    for category, sections in DATA.items():
        doc.add_page_break()
        doc.add_heading(category, level=1)
        for heading, content, question, answer in sections:
            doc.add_heading(f"Page {page_number}: {heading}", level=2)
            doc.add_paragraph(content)
            faq = doc.add_paragraph()
            run = faq.add_run("Frequently Asked Question")
            run.bold = True
            run.font.color.rgb = RGBColor(0, 80, 160)
            q = doc.add_paragraph()
            q.add_run("Q: ").bold = True
            q.add_run(question)
            a = doc.add_paragraph()
            a.add_run("A: ").bold = True
            a.add_run(answer)
            page_number += 1

    for sec in doc.sections:
        footer = sec.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        footer.add_run("AI Chatbot Knowledge Dataset")

    doc.save(output)
    return page_number - 1


if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "AI_Chatbot_Knowledge_Dataset.docx"
    print(f"Created {target} with {create_dataset(target)} sections.")
