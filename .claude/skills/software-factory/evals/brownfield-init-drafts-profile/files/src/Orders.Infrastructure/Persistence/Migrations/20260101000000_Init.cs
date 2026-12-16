using Microsoft.EntityFrameworkCore.Migrations;

namespace Orders.Infrastructure.Persistence.Migrations;

public partial class Init : Migration
{
    protected override void Up(MigrationBuilder mb) =>
        mb.CreateTable("Orders", t => new
        {
            Id = t.Column<Guid>(), TenantId = t.Column<Guid>(), Status = t.Column<int>(), Total = t.Column<decimal>()
        }, constraints: c => c.PrimaryKey("PK_Orders", x => x.Id));

    protected override void Down(MigrationBuilder mb) => mb.DropTable("Orders");
}
