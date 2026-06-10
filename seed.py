"""
Seed script — populates the database with sample data.

Creates:
- 2 tenants: "Acme Corp" and "Beta LLC"
- 3 users per tenant
- 3 categories per tenant
- 5 tags per tenant
- 10 documents per tenant
- 3 rules per tenant

Usage:
    docker-compose exec app python seed.py
"""

import uuid
import asyncio
from datetime import datetime, timezone

from sqlalchemy import text
from passlib.hash import bcrypt

from app.core.database import async_session_factory, engine
from app.models import (
    Tenant, User, Category, Tag, Document, DocumentTag, Rule,
    DocumentStatus,
)


async def seed():
    """Create seed data."""
    async with async_session_factory() as db:
        # ── Tenants ──────────────────────────────────────────────────────────
        tenants_data = [
            {"name": "Acme Corp"},
            {"name": "Beta LLC"},
        ]
        tenants = []
        for td in tenants_data:
            t = Tenant(**td)
            db.add(t)
            tenants.append(t)
        await db.flush()
        print(f"[+] Created {len(tenants)} tenants")

        for tenant in tenants:
            # ── Users ────────────────────────────────────────────────────────
            users_data = [
                {"email": f"admin@{tenant.name.lower().replace(' ', '')}.com"},
                {"email": f"editor@{tenant.name.lower().replace(' ', '')}.com"},
                {"email": f"viewer@{tenant.name.lower().replace(' ', '')}.com"},
            ]
            for ud in users_data:
                u = User(
                    tenant_id=tenant.id,
                    email=ud["email"],
                    hashed_password=bcrypt.hash("password123"),
                )
                db.add(u)
            print(f"  [+] Created 3 users for {tenant.name}")

            # ── Categories ───────────────────────────────────────────────────
            category_names = ["Invoices", "Contracts", "Reports"]
            categories = []
            for cn in category_names:
                c = Category(tenant_id=tenant.id, name=cn)
                db.add(c)
                categories.append(c)
            await db.flush()
            print(f"  [+] Created 3 categories for {tenant.name}")

            # ── Tags ────────────────────────────────────────────────────────
            tag_names = ["urgent", "reviewed", "draft", "final", "archived"]
            tags = []
            for tn in tag_names:
                t = Tag(tenant_id=tenant.id, name=tn)
                db.add(t)
                tags.append(t)
            await db.flush()
            print(f"  [+] Created 5 tags for {tenant.name}")

            # ── Documents ───────────────────────────────────────────────────
            documents_data = [
                {
                    "title": "Q1 Revenue Invoice",
                    "content": "Invoice for Q1 revenue totaling $150,000. Payment due within 30 days of receipt. Includes all service fees and applicable taxes.",
                    "category_idx": 0,
                },
                {
                    "title": "Vendor Agreement 2024",
                    "content": "This vendor agreement outlines the terms and conditions between the parties for supply of raw materials and finished goods for fiscal year 2024.",
                    "category_idx": 1,
                },
                {
                    "title": "Annual Performance Report",
                    "content": "Comprehensive report on annual company performance including KPIs, revenue growth, customer acquisition metrics, and strategic objectives.",
                    "category_idx": 2,
                },
                {
                    "title": "Consulting Services Invoice",
                    "content": "Invoice for consulting services rendered in February. Total amount: $25,000. Services include strategy consulting and market analysis.",
                    "category_idx": 0,
                },
                {
                    "title": "NDA with Partner Inc",
                    "content": "Non-disclosure agreement between our organization and Partner Inc regarding proprietary technology and trade secrets.",
                    "category_idx": 1,
                },
                {
                    "title": "Monthly Sales Report - March",
                    "content": "March sales figures showing a 15% increase over February. Top performing regions include Northeast and West Coast territories.",
                    "category_idx": 2,
                },
                {
                    "title": "Equipment Purchase Invoice",
                    "content": "Invoice for the purchase of new manufacturing equipment. Total cost: $500,000 including installation and warranty coverage.",
                    "category_idx": 0,
                },
                {
                    "title": "Service Level Agreement",
                    "content": "SLA defining uptime guarantees, response times, and escalation procedures for our cloud hosting services.",
                    "category_idx": 1,
                },
                {
                    "title": "Customer Satisfaction Survey Results",
                    "content": "Analysis of Q1 customer satisfaction survey showing 92% satisfaction rate. Key areas for improvement: response time and documentation.",
                    "category_idx": 2,
                },
                {
                    "title": "Office Supplies Invoice",
                    "content": "Monthly invoice for office supplies and stationery. Total amount: $3,500. Delivered to headquarters and regional offices.",
                    "category_idx": 0,
                },
            ]

            for i, dd in enumerate(documents_data):
                doc = Document(
                    tenant_id=tenant.id,
                    title=dd["title"],
                    content=dd["content"],
                    category_id=categories[dd["category_idx"]].id,
                    status=DocumentStatus.PENDING,
                )
                db.add(doc)
                await db.flush()

                # Attach 1-2 tags per document
                tag_indices = [i % len(tags), (i + 1) % len(tags)]
                for ti in tag_indices:
                    dt = DocumentTag(document_id=doc.id, tag_id=tags[ti].id)
                    db.add(dt)

            await db.flush()
            print(f"  [+] Created 10 documents for {tenant.name}")

            # ── Rules ───────────────────────────────────────────────────────
            rules_data = [
                {
                    "name": "Invoice Detection",
                    "conditions": [
                        {"field": "title", "operator": "contains", "value": "invoice"}
                    ],
                    "enabled": True,
                },
                {
                    "name": "High Value Check",
                    "conditions": [
                        {"field": "content", "operator": "contains", "value": "500,000"}
                    ],
                    "enabled": True,
                },
                {
                    "name": "Contract Classifier",
                    "conditions": [
                        {"field": "title", "operator": "contains", "value": "agreement"},
                        {"field": "content", "operator": "contains", "value": "terms and conditions"},
                    ],
                    "enabled": True,
                },
            ]
            for rd in rules_data:
                r = Rule(tenant_id=tenant.id, **rd)
                db.add(r)
            await db.flush()
            print(f"  [+] Created 3 rules for {tenant.name}")

        await db.commit()
        print("\n[SUCCESS] Seed data created successfully!")

        # Print tenant IDs for easy testing
        for t in tenants:
            print(f"   {t.name}: X-Tenant-ID = {t.id}")


if __name__ == "__main__":
    asyncio.run(seed())
