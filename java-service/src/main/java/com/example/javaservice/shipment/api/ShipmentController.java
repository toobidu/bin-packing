package com.example.javaservice.shipment.api;

import com.example.javaservice.shipment.api.dto.CreateShipmentRequest;
import com.example.javaservice.shipment.api.dto.ShipmentResponse;
import com.example.javaservice.shipment.application.CreateShipmentUseCase;
import com.example.javaservice.shipment.application.dto.CreateShipmentCommand;
import com.example.javaservice.shipment.application.dto.ShipmentView;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/shipments")
public class ShipmentController {

    private final CreateShipmentUseCase createShipmentUseCase;

    public ShipmentController(CreateShipmentUseCase createShipmentUseCase) {
        this.createShipmentUseCase = createShipmentUseCase;
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public ShipmentResponse createShipment(@Valid @RequestBody CreateShipmentRequest request) {
        ShipmentView view = createShipmentUseCase.execute(new CreateShipmentCommand(
            request.shipmentCode(),
            request.origin(),
            request.destination(),
            request.plannedDate()
        ));

        return new ShipmentResponse(
            view.id(),
            view.shipmentCode(),
            view.origin(),
            view.destination(),
            view.plannedDate(),
            view.status(),
            view.createdAt()
        );
    }
}
