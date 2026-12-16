using Orders.Domain.Entities;

namespace Orders.Application.Orders;

public interface IOrderRepository
{
    Task<Order?> GetAsync(Guid tenantId, Guid orderId, CancellationToken ct);
    Task SaveAsync(Order order, CancellationToken ct);
}
