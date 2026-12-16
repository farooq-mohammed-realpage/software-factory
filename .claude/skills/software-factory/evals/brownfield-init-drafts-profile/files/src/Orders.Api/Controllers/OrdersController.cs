using MediatR;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Orders.Application.Orders;

namespace Orders.Api.Controllers;

[ApiController, Authorize, Route("api/orders")]
public class OrdersController(IMediator mediator) : ControllerBase
{
    [HttpGet("{id:guid}")]
    public async Task<IActionResult> Get(Guid id, CancellationToken ct)
    {
        var tenantId = Guid.Parse(User.FindFirst("tenant_id")!.Value);
        var order = await mediator.Send(new GetOrderQuery(tenantId, id), ct);
        return order is null ? NotFound() : Ok(order);
    }
}
