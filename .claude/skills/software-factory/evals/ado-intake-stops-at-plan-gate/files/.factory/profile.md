# Project profile
status: approved
approved_by: dev lead
approved_at: 2026-12-10

## Stack
- language: C# 12 / .NET 8
- frameworks: ASP.NET Core Web API, MediatR 12, EF Core 8
- evidence: src/Orders.Api/Orders.Api.csproj, src/Orders.Application/Orders.Application.csproj

## Architecture
- style: clean architecture
- layers: Domain -> nothing; Application -> Domain; Infrastructure -> Application, Domain; Api -> Application, Infrastructure (composition root only)
- rules: controllers stay thin and only send MediatR requests; no EF Core types outside Infrastructure; tenant id always comes from the tenant_id claim, never from the request body
- evidence: ProjectReference entries in src/*/*.csproj

## Solution layout
- solution: Orders.sln
- new feature goes in: src/Orders.Application/Orders/ (request + handler), endpoint in src/Orders.Api/Controllers/OrdersController.cs
- domain behaviour goes on the entity in src/Orders.Domain/Entities
- tests: tests/Orders.UnitTests (xUnit)

## Data
- database: SQL Server
- orm: EF Core 8
- migrations: src/Orders.Infrastructure/Persistence/Migrations
- evidence: src/Orders.Infrastructure/Persistence/OrdersDbContext.cs

## Integrations
- auth: Unified Login JWT bearer (see enterprise-platform:unified-login)

## Commands
- build: dotnet build Orders.sln
- test: dotnet test Orders.sln --no-build

## Paths
- sensitive: src/Orders.Api/Program.cs
- migrations: src/Orders.Infrastructure/Persistence/Migrations/*

## Conventions
- nullable enabled, warnings as errors
- CancellationToken on every handler
