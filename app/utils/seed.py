import json
from app.extensions import db
from app.models import (
    Role,
    Founder,
    Partner,
    PartnerExperience,
    Service,
    EventCategory,
    WebsiteSetting,
)


DEFAULT_ROLES = [
    ("participant", "Event participant"),
    ("client", "Quotation and booking client"),
    ("volunteer", "On-ground event volunteer"),
    ("event_manager", "Event operations manager"),
    ("admin", "Platform administrator"),
    ("super_admin", "Super administrator"),
]

DEFAULT_SERVICES = [
    {
        "slug": "robowars",
        "name": "RoboWars",
        "category": "Combat Robotics",
        "short_description": "Arena infrastructure, technical assistance, team outreach, judge coordination, tournament operations and media coverage.",
        "full_description": "EVOQ offers coordinated RoboWars event solutions in collaboration with The Robo Battleground, bringing together technical support, competition management and participant engagement.",
        "deliverables": [
            {"title": "Arena infrastructure", "desc": "Arena setup and operational coordination with our arena partner."},
            {"title": "Technical support", "desc": "On-ground technical assistance, troubleshooting and competition coordination."},
            {"title": "Team participation support", "desc": "Participant outreach, team registration, communication and coordination; no guaranteed turnout."},
            {"title": "Judge support", "desc": "Assistance sourcing and coordinating qualified judges, subject to availability and agreed event requirements."},
            {"title": "Competition management", "desc": "Weight categories, rulebooks, match schedules, tournament brackets, scoring and results."},
            {"title": "Safety coordination", "desc": "Inspection procedures, arena protocols and safety planning with qualified personnel; final safety arrangements must be agreed for each event."},
            {"title": "Complete event execution", "desc": "Planning, logistics and on-ground coordination according to agreed scope."},
        ],
        "quote_category": "RoboWars",
        "display_order": 1,
        "is_featured": True,
    },
    {
        "slug": "robosoccer",
        "name": "RoboSoccer",
        "category": "Hardware Events",
        "short_description": "Field setup, team coordination, technical support, referee coordination, scheduling and scoring.",
        "full_description": "Structured RoboSoccer tournament operations including arena/field layout, match scheduling, referee coordination and live scoring.",
        "deliverables": [
            {"title": "Field Setup", "desc": "Goalpost, turf/surface marking and boundary setup."},
            {"title": "Match Operations", "desc": "Bracket scheduling, referee coordination and scoring."},
            {"title": "Technical Support", "desc": "On-ground troubleshooting and bot inspection."},
        ],
        "quote_category": "RoboSoccer",
        "display_order": 2,
        "is_featured": True,
    },
    {
        "slug": "robohurdle-race",
        "name": "RoboHurdle Race",
        "category": "Hardware Events",
        "short_description": "Obstacle course planning, track setup, technical assistance, timing, judging and results.",
        "full_description": "Custom obstacle course design and timed robotics racing operations for campus and institutional techfests.",
        "deliverables": [
            {"title": "Obstacle Course Planning", "desc": "Modular hurdle layout tailored to venue space."},
            {"title": "Track Setup & Timing", "desc": "Lap timing, penalty tracking and leaderboard management."},
        ],
        "quote_category": "RoboHurdle Race",
        "display_order": 3,
        "is_featured": True,
    },
    {
        "slug": "rc-events",
        "name": "RC Events",
        "category": "Hardware Events",
        "short_description": "Remote-controlled vehicle racing and obstacle challenges, track setup, participant coordination, timing and results.",
        "full_description": "End-to-end coordination for RC car racing and off-road/obstacle challenges with structured heats and timing.",
        "deliverables": [
            {"title": "Track Setup", "desc": "Custom track layout, barriers and pit-zone coordination."},
            {"title": "Timing & Results", "desc": "Heat scheduling, lap timing and final standings."},
        ],
        "quote_category": "RC Events",
        "display_order": 4,
        "is_featured": True,
    },
    {
        "slug": "techfests",
        "name": "Techfests",
        "category": "Event Management",
        "short_description": "Planning, logistics, technical competition coordination and event execution.",
        "full_description": "Comprehensive technical festival planning, vendor coordination, competition management and on-ground execution.",
        "deliverables": [
            {"title": "Planning & Logistics", "desc": "Schedule architecture, venue flow and operations."},
            {"title": "Competition Coordination", "desc": "Multi-track technical event management."},
        ],
        "quote_category": "Techfests",
        "display_order": 5,
        "is_featured": True,
    },
    {
        "slug": "media-production",
        "name": "Media & Production",
        "category": "Media",
        "short_description": "Photography, videography, promotional creatives, reels, social media coverage and aftermovies.",
        "full_description": "Standalone and bundled media production for technical events: event photography, competition and behind-the-scenes coverage, videography, highlight reels, posters, digital branding, social updates, edited photographs and aftermovies. Live streaming is subject to scope and availability.",
        "deliverables": [
            {"title": "Event Photography", "desc": "Competition and behind-the-scenes coverage with edited photographs."},
            {"title": "Videography & Reels", "desc": "Highlight reels, promotional videos and aftermovies."},
            {"title": "Digital Branding", "desc": "Posters, creatives and social media coverage."},
            {"title": "Live Streaming Support", "desc": "Subject to scope, venue connectivity and availability."},
        ],
        "quote_category": "Media & Production",
        "display_order": 6,
        "is_featured": True,
    },
    {
        "slug": "technical-support",
        "name": "Technical Support",
        "category": "Support",
        "short_description": "Equipment coordination, troubleshooting and on-ground assistance.",
        "full_description": "Dedicated on-ground technical personnel for robotics and hardware competitions.",
        "deliverables": [],
        "quote_category": "Robotics Competitions",
        "display_order": 7,
        "is_featured": False,
    },
    {
        "slug": "team-participation-support",
        "name": "Team Participation Support",
        "category": "Support",
        "short_description": "Outreach, invitations, registration and participant communication; no guaranteed turnout.",
        "full_description": "Structured outreach and registration management to help institutions connect with robotics and engineering teams.",
        "deliverables": [],
        "quote_category": "Robotics Competitions",
        "display_order": 8,
        "is_featured": False,
    },
    {
        "slug": "judge-support",
        "name": "Judge Support",
        "category": "Support",
        "short_description": "Sourcing and coordinating suitable judges, scoring sheets and evaluation workflows, subject to availability.",
        "full_description": "Coordination of qualified judges, rubrics and scoring sheets for technical competitions.",
        "deliverables": [],
        "quote_category": "Robotics Competitions",
        "display_order": 9,
        "is_featured": False,
    },
    {
        "slug": "customized-events",
        "name": "Customized Events",
        "category": "Custom",
        "short_description": "Tailored services and additional hardware competitions.",
        "full_description": "Bespoke event formats, workshops, hackathons and hardware challenges tailored to your institution or organization.",
        "deliverables": [],
        "quote_category": "Customized Events",
        "display_order": 10,
        "is_featured": False,
    },
]


def seed_initial_data():
    # Roles
    for name, desc in DEFAULT_ROLES:
        if not Role.query.filter_by(name=name).first():
            db.session.add(Role(name=name, description=desc))

    # Founders
    if Founder.query.count() == 0:
        founders = [
            Founder(
                name="Rajyawardhan Saxena",
                designation="Co-Founder",
                photo_filename="rajyawardhan-saxena.jpg",
                object_position="50% 35%",
                display_order=1,
                is_visible=True,
            ),
            Founder(
                name="Piyush Mahipal",
                designation="Co-Founder",
                photo_filename="piyush-mahipal.jpg",
                object_position="50% 20%",
                display_order=2,
                is_visible=True,
            ),
            Founder(
                name="Lakshya Chandera",
                designation="Co-Founder",
                photo_filename="lakshya-chandera.jpg",
                object_position="50% 20%",
                display_order=3,
                is_visible=True,
            ),
        ]
        db.session.add_all(founders)

    # Partner: The Robo Battleground
    partner = Partner.query.filter_by(slug="robo-battleground").first()
    if not partner:
        partner = Partner(
            slug="robo-battleground",
            name="The Robo Battleground",
            role_label="Arena & Collaboration Partner",
            logo_filename="robo-battleground.webp",
            summary=(
                "EVOQ collaborates with The Robo Battleground to bring arena expertise and technical "
                "coordination to combat robotics events. Together, we aim to deliver engaging, "
                "well-organized and safety-focused competitive robotics experiences."
            ),
            details=(
                "As EVOQ's arena and collaboration partner, The Robo Battleground supports combat "
                "robotics infrastructure, arena coordination and technical operations."
            ),
            is_visible=True,
        )
        db.session.add(partner)
        db.session.flush()

        experiences = [
            "SPHINX'25",
            "SPHINX'26",
            "APOGEE'26",
            "IIT Delhi",
            "Manipal University Jaipur",
            "NIT Hamirpur",
            "SRM Lucknow",
            "Nirma University",
        ]
        for idx, title in enumerate(experiences, start=1):
            db.session.add(
                PartnerExperience(
                    partner_id=partner.id,
                    title=title,
                    display_order=idx,
                    is_visible=True,
                )
            )

    # Services
    for svc in DEFAULT_SERVICES:
        if not Service.query.filter_by(slug=svc["slug"]).first():
            db.session.add(
                Service(
                    slug=svc["slug"],
                    name=svc["name"],
                    category=svc["category"],
                    short_description=svc["short_description"],
                    full_description=svc["full_description"],
                    deliverables_json=json.dumps(svc["deliverables"]),
                    quote_category=svc["quote_category"],
                    display_order=svc["display_order"],
                    is_featured=svc["is_featured"],
                    is_active=True,
                )
            )

    # Event Categories
    categories = [
        ("robowars", "RoboWars"),
        ("robotics", "Robotics Competitions"),
        ("hardware", "Hardware Events"),
        ("workshops", "Workshops"),
        ("hackathons", "Hackathons"),
        ("techfests", "Techfests"),
    ]
    for slug, name in categories:
        if not EventCategory.query.filter_by(slug=slug).first():
            db.session.add(EventCategory(slug=slug, name=name))

    # Website Settings
    if not WebsiteSetting.query.filter_by(key="site_tagline").first():
        db.session.add(WebsiteSetting(key="site_tagline", value="Where ideas become experiences."))

    db.session.commit()
