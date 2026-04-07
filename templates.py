"""Email templates by industry sheet name. Each returns (subject, body_plain_text)."""

from collections.abc import Callable

_LINKS = """GitHub: https://github.com/DebdootManna
LinkedIn: https://www.linkedin.com/in/debdootmanna/
Portfolio: https://www.debdootmanna.codes/"""


def template_defence(company_name: str) -> tuple[str, str]:
    subject = f"Internship inquiry — security-conscious engineering | {company_name}"
    body = f"""Dear {company_name} team,

I am Debdoot Manna, a B.Tech 3rd Year Computer Science student at Charotar University of Science and Technology (CHARUSAT), CSPIT. I am a cybersecurity enthusiast (planning CEH/ECDE/CHFI) with strong fundamentals in ethical hacking and secure design.

I am excited by {company_name}'s work in defence technology—especially embedded systems, secure communications, and signal-processing-heavy stacks where reliability matters. I bring hands-on Python, networking, machine learning (computer vision), and full-stack experience, and I learn fast in constrained, security-sensitive environments.

{_LINKS}

I would welcome a short conversation about an internship or entry-level opportunity where I can contribute meaningfully while growing with your team.

Thank you for your time.

Best regards,
Debdoot Manna
"""
    return subject, body


def template_biotech(company_name: str) -> tuple[str, str]:
    subject = f"Internship interest — Python, ML & data for life sciences | {company_name}"
    body = f"""Dear {company_name} team,

My name is Debdoot Manna; I am pursuing B.Tech CSE (3rd year) at CHARUSAT, CSPIT. I enjoy building rigorous, data-driven software and am especially interested in how computation accelerates biology and medicine.

I am drawn to {company_name}'s focus area and would like to contribute across Python tooling, data analysis, and ML pipelines relevant to bioinformatics, medical imaging, or discovery workflows. My background includes ML (computer vision), full-stack engineering, and disciplined experimentation.

{_LINKS}

If there is room for an intern or early-career contributor, I would be grateful for the chance to speak with you.

Thank you,
Debdoot Manna
"""
    return subject, body


def template_space(company_name: str) -> tuple[str, str]:
    subject = f"Internship inquiry — CV, embedded & data pipelines | {company_name}"
    body = f"""Dear {company_name} team,

I am Debdoot Manna, a third-year B.Tech Computer Science student at CHARUSAT (CSPIT). I follow the Indian space startup ecosystem closely and admire the pace at which teams like yours ship mission-critical systems.

I am eager to support {company_name} in areas such as computer vision on satellite imagery, embedded software, and reliable data pipelines. I code primarily in Python, have ML/CV project experience, and enjoy full-stack work when it helps operators understand complex telemetry faster.

{_LINKS}

I would appreciate guidance on any internship or entry-level openings where I can learn while contributing.

Warm regards,
Debdoot Manna
"""
    return subject, body


def template_robots(company_name: str) -> tuple[str, str]:
    subject = f"Internship interest — perception, robotics software & dashboards | {company_name}"
    body = f"""Dear {company_name} team,

I am Debdoot Manna, studying B.Tech CSE (3rd year) at CHARUSAT, CSPIT. I am passionate about robots that must perceive and act in the real world, not just in simulation.

For {company_name}, I would love to contribute around computer vision, sensor fusion, and practical robotics software; I have been building ML (CV) projects and full-stack dashboards, and I am actively strengthening ROS-style tooling familiarity.

{_LINKS}

If you host interns or junior engineers, I would be thrilled to discuss how I can help on your roadmap.

Best,
Debdoot Manna
"""
    return subject, body


def template_automobile(company_name: str) -> tuple[str, str]:
    subject = f"Internship inquiry — ADAS, embedded & connected mobility | {company_name}"
    body = f"""Dear {company_name} team,

My name is Debdoot Manna; I am a B.Tech 3rd Year CSE student at CHARUSAT, CSPIT. Modern mobility sits at the intersection of embedded systems, perception, and cloud-connected UX—and that is exactly where I want to grow.

I am writing to explore opportunities with {company_name} across ADAS-oriented computer vision, IoT integration, firmware-adjacent scripting in Python, and full-stack dashboards for operations or fleet insights.

{_LINKS}

Could we connect about an internship or entry-level role aligned with your needs?

Thank you for your consideration.

Regards,
Debdoot Manna
"""
    return subject, body


def template_toys(company_name: str) -> tuple[str, str]:
    subject = f"Internship interest — playful hardware, IoT & product UX | {company_name}"
    body = f"""Dear {company_name} team,

I am Debdoot Manna, pursuing B.Tech Computer Science (3rd year) at CHARUSAT, CSPIT. I love products that blend physical play with software—and the product discipline required to ship them.

I would be excited to help {company_name} with firmware/IoT integration, mobile-aware experiences, rapid prototyping, and full-stack tooling where it improves UX. My toolkit includes Python, web development, ML (computer vision), and careful attention to real users.

{_LINKS}

If you are open to interns or junior contributors, I would welcome a conversation.

Thanks,
Debdoot Manna
"""
    return subject, body


def template_gaming(company_name: str) -> tuple[str, str]:
    subject = f"Internship inquiry — backend, tooling & ML for games | {company_name}"
    body = f"""Dear {company_name} team,

I am Debdoot Manna, a third-year B.Tech CSE student at CHARUSAT, CSPIT. Games are a demanding product surface—performance, tooling, and online services all have to hold up at scale.

I am reaching out about {company_name} because I want to contribute on backend services, developer tooling, and thoughtful ML (including game-AI adjacent experimentation), alongside full-stack work when it accelerates the team.

{_LINKS}

I would be grateful for the chance to discuss internship or entry-level opportunities.

Best regards,
Debdoot Manna
"""
    return subject, body


def template_education(company_name: str) -> tuple[str, str]:
    subject = f"Internship interest — edtech platforms, ML & secure delivery | {company_name}"
    body = f"""Dear {company_name} team,

My name is Debdoot Manna; I study B.Tech CSE (3rd year) at CHARUSAT, CSPIT. Education products need fast iteration, personalization that respects learners, and strong security posture—areas I care about deeply.

I would love to contribute to {company_name} on full-stack edtech features, ML-driven personalization experiments where appropriate, and cybersecurity awareness in how we build and operate learner-facing systems.

{_LINKS}

If you have internships or junior openings, I would appreciate the opportunity to connect.

Thank you,
Debdoot Manna
"""
    return subject, body


def template_ai(company_name: str) -> tuple[str, str]:
    subject = f"Internship inquiry — ML, CV, deployment & data | {company_name}"
    body = f"""Dear {company_name} team,

I am Debdoot Manna, a B.Tech 3rd Year Computer Science student at CHARUSAT, CSPIT. I build ML projects with emphasis on computer vision, reproducible Python engineering, and moving models toward practical deployment.

{company_name}'s work resonates with the direction I want to grow: strong fundamentals in ML, data plumbing that does not break under load, and pragmatic tooling. I also bring networking and security-minded habits from my cybersecurity self-study (cert roadmap: CEH/ECDE/CHFI).

{_LINKS}

I would be honored to discuss internship or entry-level opportunities where I can ship real value while learning from your team.

Best,
Debdoot Manna
"""
    return subject, body


def template_quantum(company_name: str) -> tuple[str, str]:
    subject = f"Exploring internship opportunities — software & quantum-adjacent computing | {company_name}"
    body = f"""Dear {company_name} team,

I am Debdoot Manna, pursuing B.Tech CSE (3rd year) at CHARUSAT, CSPIT. I am fascinated by quantum information science and want to grow excellent classical software skills alongside strong linear algebra and simulation intuition.

I am writing to {company_name} because I learn quickly, write careful Python, and enjoy building simulations, tests, and tooling that help researchers and engineers move faster—with humility about the depth still ahead of me.

{_LINKS}

If internships or entry-level roles exist for strong programmers excited about quantum stacks, I would appreciate a conversation.

Thank you,
Debdoot Manna
"""
    return subject, body


def template_semiconductor(company_name: str) -> tuple[str, str]:
    subject = f"Internship interest — validation, automation & chip-adjacent software | {company_name}"
    body = f"""Dear {company_name} team,

My name is Debdoot Manna; I am a third-year B.Tech CSE student at CHARUSAT, CSPIT. I want to work closer to the metal: silicon, bring-up, characterization, and the software that makes modern chips testable and shippable.

I am eager to support {company_name} with Python scripting for lab automation, data capture/analysis, and workflow tooling, while aggressively building fundamentals in hardware concepts, VLSI, and EDA workflows over time.

{_LINKS}

I would welcome guidance on internship or entry-level paths where curiosity and engineering discipline matter.

Regards,
Debdoot Manna
"""
    return subject, body


TEMPLATE_BY_SHEET: dict[str, Callable[[str], tuple[str, str]]] = {
    "DEFENCE": template_defence,
    "BIOTECH": template_biotech,
    "SPACE": template_space,
    "ROBOTS": template_robots,
    "AUTOMOBILE": template_automobile,
    "TOYS": template_toys,
    "GAMING": template_gaming,
    "EDUCATION": template_education,
    "AI": template_ai,
    "QUANTUM": template_quantum,
    "SEMICONDUCTOR": template_semiconductor,
}
