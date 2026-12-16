using Orders.Domain.Entities;
using Xunit;

namespace Orders.UnitTests;

public class OrderTests
{
    [Fact]
    public void New_order_is_pending() => Assert.Equal(OrderStatus.Pending, new Order().Status);
}
