using MediatR;
using Orders.Domain.Entities;

namespace Orders.Application.Orders;

public record GetOrderQuery(Guid TenantId, Guid OrderId) : IRequest<Order?>;

public class GetOrderHandler(IOrderRepository repo) : IRequestHandler<GetOrderQuery, Order?>
{
    public Task<Order?> Handle(GetOrderQuery q, CancellationToken ct) => repo.GetAsync(q.TenantId, q.OrderId, ct);
}
