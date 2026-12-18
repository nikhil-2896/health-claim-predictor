FROM eclipse-temurin:21-jdk AS build
WORKDIR /app

# Copy Maven wrapper and pom first to cache dependencies across code changes
COPY .mvn .mvn
COPY mvnw pom.xml ./
RUN sed -i 's/\r$//' mvnw && chmod +x mvnw
RUN ./mvnw -B -ntp -DskipTests dependency:go-offline || true

COPY src src
RUN ./mvnw -B -ntp -DskipTests package

FROM eclipse-temurin:21-jre-alpine
WORKDIR /app

RUN addgroup -S spring && adduser -S spring -G spring \
    && mkdir -p /app/uploads \
    && chown -R spring:spring /app
USER spring:spring

COPY --from=build /app/target/*.jar app.jar

# Tuned for 512 MB free-tier containers (override via JAVA_TOOL_OPTIONS if needed)
ENV JAVA_TOOL_OPTIONS="-XX:+UseContainerSupport -Xmx256m -XX:MaxMetaspaceSize=112m -Xss512k -XX:+UseSerialGC"
ENV STORAGE_DIR=/app/uploads

EXPOSE 8080
ENTRYPOINT ["java", "-jar", "app.jar"]
