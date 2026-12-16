namespace Orders.Domain.Entities;

public enum OrderStatus { Pending, Shipped, Delivered }

public class Order
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public Guid TenantId { get; init; }
    public OrderStatus Status { get; private set; } = OrderStatus.Pending;
    public decimal Total { get; init; }

    public void MarkShipped() => Status = OrderStatus.Shipped;
}
