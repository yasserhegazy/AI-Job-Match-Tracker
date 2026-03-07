from django.core.management.base import BaseCommand

from apps.profiles.models import Skill

SKILLS_DATA = [
    # Languages
    ("python", "Python", "language"),
    ("javascript", "JavaScript", "language"),
    ("typescript", "TypeScript", "language"),
    ("java", "Java", "language"),
    ("go", "Go", "language"),
    ("rust", "Rust", "language"),
    ("cpp", "C++", "language"),
    ("csharp", "C#", "language"),
    ("ruby", "Ruby", "language"),
    ("php", "PHP", "language"),
    ("swift", "Swift", "language"),
    ("kotlin", "Kotlin", "language"),
    ("sql", "SQL", "language"),
    ("html", "HTML", "language"),
    ("css", "CSS", "language"),
    # Backend frameworks
    ("django", "Django", "framework"),
    ("flask", "Flask", "framework"),
    ("fastapi", "FastAPI", "framework"),
    ("spring-boot", "Spring Boot", "framework"),
    ("express", "Express.js", "framework"),
    ("rails", "Ruby on Rails", "framework"),
    ("laravel", "Laravel", "framework"),
    ("dotnet", ".NET", "framework"),
    ("nest-js", "NestJS", "framework"),
    # Frontend frameworks
    ("react", "React", "framework"),
    ("angular", "Angular", "framework"),
    ("vue", "Vue.js", "framework"),
    ("next-js", "Next.js", "framework"),
    ("svelte", "Svelte", "framework"),
    ("tailwind-css", "Tailwind CSS", "framework"),
    # Databases
    ("postgresql", "PostgreSQL", "database"),
    ("mysql", "MySQL", "database"),
    ("mongodb", "MongoDB", "database"),
    ("redis", "Redis", "database"),
    ("elasticsearch", "Elasticsearch", "database"),
    ("sqlite", "SQLite", "database"),
    ("dynamodb", "DynamoDB", "database"),
    ("cassandra", "Cassandra", "database"),
    # DevOps & Cloud
    ("docker", "Docker", "devops"),
    ("kubernetes", "Kubernetes", "devops"),
    ("aws", "AWS", "devops"),
    ("gcp", "Google Cloud", "devops"),
    ("azure", "Azure", "devops"),
    ("terraform", "Terraform", "devops"),
    ("ansible", "Ansible", "devops"),
    ("ci-cd", "CI/CD", "devops"),
    ("github-actions", "GitHub Actions", "devops"),
    ("jenkins", "Jenkins", "devops"),
    ("nginx", "Nginx", "devops"),
    # Tools
    ("git", "Git", "tool"),
    ("linux", "Linux", "tool"),
    ("jira", "Jira", "tool"),
    ("figma", "Figma", "tool"),
    ("postman", "Postman", "tool"),
    ("webpack", "Webpack", "tool"),
    ("vite", "Vite", "tool"),
    # Data & ML
    ("pandas", "Pandas", "data"),
    ("numpy", "NumPy", "data"),
    ("scikit-learn", "scikit-learn", "data"),
    ("tensorflow", "TensorFlow", "data"),
    ("pytorch", "PyTorch", "data"),
    ("spark", "Apache Spark", "data"),
    ("tableau", "Tableau", "data"),
    ("power-bi", "Power BI", "data"),
    # Concepts
    ("system-design", "System Design", "concept"),
    ("microservices", "Microservices", "concept"),
    ("rest-api", "REST API", "concept"),
    ("graphql", "GraphQL", "concept"),
    ("tdd", "Test-Driven Development", "concept"),
    ("agile", "Agile/Scrum", "concept"),
    ("design-patterns", "Design Patterns", "concept"),
    ("data-structures", "Data Structures", "concept"),
    ("algorithms", "Algorithms", "concept"),
    ("oop", "Object-Oriented Programming", "concept"),
    ("functional-programming", "Functional Programming", "concept"),
    # Testing
    ("unit-testing", "Unit Testing", "testing"),
    ("integration-testing", "Integration Testing", "testing"),
    ("e2e-testing", "E2E Testing", "testing"),
    ("pytest", "pytest", "testing"),
    ("jest", "Jest", "testing"),
    ("cypress", "Cypress", "testing"),
    ("selenium", "Selenium", "testing"),
    # Security
    ("oauth", "OAuth", "security"),
    ("jwt", "JWT", "security"),
    ("encryption", "Encryption", "security"),
    # Mobile
    ("react-native", "React Native", "mobile"),
    ("flutter", "Flutter", "mobile"),
    # Messaging & Queues
    ("rabbitmq", "RabbitMQ", "messaging"),
    ("kafka", "Apache Kafka", "messaging"),
    ("celery", "Celery", "messaging"),
]


class Command(BaseCommand):
    help = "Seed the skills master table with common tech skills"

    def handle(self, *args, **options):
        created_count = 0
        for slug, display_name, category in SKILLS_DATA:
            _, created = Skill.objects.get_or_create(
                slug=slug,
                defaults={"display_name": display_name, "category": category},
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {created_count} new skills (total: {Skill.objects.count()})"
            )
        )
