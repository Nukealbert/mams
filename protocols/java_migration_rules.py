"""
MAMS — Java Migration Protocol Rules

Injected into agent LLM prompts for Java/Spring Boot migrations.
Rules cover:
  - Spring Boot 2.x → 3.x (javax → jakarta, Security 6, actuator changes)
  - Java 8/11 → Java 21 LTS (records, sealed classes, virtual threads)
  - JUnit 4 → JUnit 5 annotation map
"""

# ─── javax → jakarta package map ─────────────────────────────────────────────

JAVAX_TO_JAKARTA_MAP: dict[str, str] = {
    "javax.persistence":            "jakarta.persistence",
    "javax.validation":             "jakarta.validation",
    "javax.servlet":                "jakarta.servlet",
    "javax.transaction":            "jakarta.transaction",
    "javax.annotation":             "jakarta.annotation",
    "javax.inject":                 "jakarta.inject",
    "javax.mail":                   "jakarta.mail",
    "javax.ws.rs":                  "jakarta.ws.rs",
    "javax.xml.bind":               "jakarta.xml.bind",
    "javax.el":                     "jakarta.el",
    "javax.websocket":              "jakarta.websocket",
    "javax.json":                   "jakarta.json",
    "javax.interceptor":            "jakarta.interceptor",
    "javax.enterprise":             "jakarta.enterprise",
    "javax.faces":                  "jakarta.faces",
    "javax.resource":               "jakarta.resource",
}

# ─── Spring Boot 2 → 3 property renames ──────────────────────────────────────

SPRING_BOOT_2_TO_3_PROPERTY_MAP: dict[str, str] = {
    # DataSource / JPA
    "spring.datasource.initialization-mode":                "spring.sql.init.mode",
    "spring.jpa.hibernate.use-new-id-generator-mappings":   "spring.jpa.hibernate.id.new_generator_mappings",
    # Actuator
    "management.endpoint.health.show-details":              "management.endpoint.health.show-details",
    "management.endpoints.web.exposure.include":            "management.endpoints.web.exposure.include",
    # Security
    "spring.security.user.password":                        "spring.security.user.password",
    # MVC
    "spring.mvc.pathmatch.use-suffix-pattern":              "REMOVED (use PathPatternParser by default)",
    # Logging
    "logging.pattern.dateformat":                           "logging.pattern.dateformat",
    # Kafka
    "spring.kafka.consumer.auto-offset-reset":              "spring.kafka.consumer.auto-offset-reset",
    # Redis
    "spring.redis.host":                                    "spring.data.redis.host",
    "spring.redis.port":                                    "spring.data.redis.port",
    # MongoDB
    "spring.data.mongodb.uri":                              "spring.data.mongodb.uri",
}

# ─── JUnit 4 → JUnit 5 annotation map ────────────────────────────────────────

JUNIT4_TO_JUNIT5_ANNOTATION_MAP: dict[str, str] = {
    "@Test":                        "@Test (from org.junit.jupiter.api)",
    "@Before":                      "@BeforeEach",
    "@After":                       "@AfterEach",
    "@BeforeClass":                 "@BeforeAll (+ static method)",
    "@AfterClass":                  "@AfterAll (+ static method)",
    "@Ignore":                      "@Disabled",
    "@RunWith(X.class)":            "@ExtendWith(X.class)",
    "@Rule":                        "Use JUnit 5 extensions instead",
    "@ClassRule":                   "Use @ExtendWith with static fields",
    "ExpectedException.none()":     "assertThrows() lambda",
    "Assert.assertEquals":          "Assertions.assertEquals (from org.junit.jupiter.api)",
    "Assert.assertTrue":            "Assertions.assertTrue",
    "Assert.assertFalse":           "Assertions.assertFalse",
    "Assert.assertNull":            "Assertions.assertNull",
    "Assert.assertNotNull":         "Assertions.assertNotNull",
    "Assert.assertThrows":          "Assertions.assertThrows",
    "@Test(expected=X.class)":      "assertThrows(X.class, () -> { ... })",
    "@Test(timeout=N)":             "@Timeout(N) or assertTimeout()",
    "@Category":                    "@Tag",
    "@Parameterized":               "@ParameterizedTest + @ValueSource / @MethodSource",
}

# ─── Prompt context generators ────────────────────────────────────────────────

def as_prompt_context_spring() -> str:
    """Returns the Spring Boot 2→3 migration rules as an LLM prompt context string."""
    javax_lines = "\n".join(f"  {old} → {new}" for old, new in JAVAX_TO_JAKARTA_MAP.items())
    property_lines = "\n".join(
        f"  {old} → {new}" for old, new in SPRING_BOOT_2_TO_3_PROPERTY_MAP.items()
    )
    return f"""
=== SPRING BOOT 2 → 3 MIGRATION RULES ===

RULE SB1 — javax → jakarta namespace (BREAKING CHANGE):
Every javax.* import must be replaced with its jakarta.* equivalent:
{javax_lines}

RULE SB2 — WebSecurityConfigurerAdapter is REMOVED:
  BEFORE (Spring Boot 2):
    @Configuration
    public class SecurityConfig extends WebSecurityConfigurerAdapter {{
        @Override protected void configure(HttpSecurity http) throws Exception {{ ... }}
    }}
  AFTER (Spring Boot 3 / Spring Security 6):
    @Configuration
    @EnableWebSecurity
    public class SecurityConfig {{
        @Bean
        public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {{
            http.authorizeHttpRequests(auth -> auth.anyRequest().authenticated());
            return http.build();
        }}
    }}

RULE SB3 — Spring Data repository query API changes:
  - JpaRepository.findById() returns Optional<T> (unchanged)
  - Pageable.unpaged() → Pageable.unpaged() (unchanged)
  - @Query JPQL still works — verify HQL compatibility with Hibernate 6
  - CrudRepository.findAll() → still works but check @Transactional scoping

RULE SB4 — application.properties renames:
{property_lines}

RULE SB5 — Actuator base path:
  Spring Boot 3 sets management.endpoints.web.base-path=/actuator by default.
  Verify /health and /info endpoints are properly exposed.

RULE SB6 — Hibernate 6 / Jakarta Persistence:
  - @GeneratedValue(strategy=GenerationType.AUTO) behavior changed — prefer IDENTITY or SEQUENCE
  - @OneToMany fetch type changes: verify no N+1 queries introduced
  - Named queries: verify HQL syntax compatibility

RULE SB7 — Build / Maven pom.xml:
  - Update spring-boot-starter-parent to 3.x
  - Add <java.version>17</java.version> or <java.version>21</java.version>
  - Remove deprecated spring-boot-starter-data-jpa exclusions if any
  - Add jakarta.xml.bind-api if using JAXB

RULE SB8 — Circular dependency detection:
  Spring Boot 3 fails on circular dependencies by default.
  Fix circular deps with @Lazy injection or refactoring to use events.
"""


def as_prompt_context_junit() -> str:
    """Returns the JUnit 4 → JUnit 5 migration rules as an LLM prompt context string."""
    annotation_lines = "\n".join(
        f"  {old} → {new}" for old, new in JUNIT4_TO_JUNIT5_ANNOTATION_MAP.items()
    )
    return f"""
=== JUNIT 4 → JUNIT 5 MIGRATION RULES ===

RULE J1 — Annotation migration (CRITICAL — different packages):
{annotation_lines}

RULE J2 — Import changes:
  REMOVE: import org.junit.Test; import org.junit.Assert;
  ADD:    import org.junit.jupiter.api.Test; import org.junit.jupiter.api.Assertions;
  REMOVE: import org.junit.runner.RunWith;
  ADD:    import org.junit.jupiter.api.extension.ExtendWith;

RULE J3 — Spring Boot test integration:
  BEFORE: @RunWith(SpringRunner.class) @SpringBootTest
  AFTER:  @SpringBootTest  (SpringExtension is auto-registered in Spring Boot 2.1+)

RULE J4 — Mockito integration:
  BEFORE: @RunWith(MockitoJUnitRunner.class)
  AFTER:  @ExtendWith(MockitoExtension.class)

RULE J5 — Expected exception migration:
  BEFORE:
    @Test(expected = IllegalArgumentException.class)
    public void testMethod() {{ ... }}
  AFTER:
    @Test
    void testMethod() {{
        assertThrows(IllegalArgumentException.class, () -> {{ ... }});
    }}

RULE J6 — Test visibility:
  JUnit 5 test methods do NOT need to be public.
  Remove public modifier from all @Test methods: public void → void
"""


def as_prompt_context_java21() -> str:
    """Returns Java 8/11 → Java 21 modernization rules."""
    return """
=== JAVA 8/11 → JAVA 21 MODERNIZATION RULES ===

RULE JV1 — Records (replaces value POJOs / Lombok @Data):
  BEFORE (Java 8):
    public class Point {
        private final int x, y;
        public Point(int x, int y) { this.x = x; this.y = y; }
        public int x() { return x; } public int y() { return y; }
        @Override public boolean equals(...) { ... }
    }
  AFTER (Java 16+):
    public record Point(int x, int y) {}

RULE JV2 — Sealed classes (replaces inheritance hierarchies):
  public sealed interface Shape permits Circle, Rectangle, Triangle {}
  public record Circle(double radius) implements Shape {}

RULE JV3 — Pattern matching instanceof (Java 16+):
  BEFORE: if (obj instanceof String) { String s = (String) obj; ... }
  AFTER:  if (obj instanceof String s) { ... }

RULE JV4 — Text blocks (Java 15+):
  BEFORE: String json = "{\\n  \\"key\\": \\"value\\"\\n}";
  AFTER:  String json = \"\"\"
              {
                "key": "value"
              }
              \"\"\";

RULE JV5 — Virtual Threads (Java 21 — Project Loom):
  For I/O-bound tasks, consider replacing thread pools with virtual threads:
  ExecutorService es = Executors.newVirtualThreadPerTaskExecutor();
  Spring Boot 3.2+ auto-configures virtual threads when enabled:
  spring.threads.virtual.enabled=true

RULE JV6 — switch expressions (Java 14+):
  BEFORE: switch(day) { case MONDAY: x = 1; break; default: x = 0; }
  AFTER:  int x = switch(day) { case MONDAY -> 1; default -> 0; };

RULE JV7 — Deprecated API removals:
  - Remove: sun.misc.Unsafe direct usage (use VarHandles or MethodHandles)
  - Remove: Thread.stop() / Thread.suspend() / Thread.resume()
  - Remove: finalize() methods (use Cleaner API instead)
  - Remove: RMISecurityManager
  - Update: SecurityManager (removed in Java 17) → use Java EE security or Spring Security
"""
