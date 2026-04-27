package com.example.javaservice.shipment.application;

import com.example.javaservice.shipment.application.dto.CreateShipmentCommand;
import com.example.javaservice.shipment.application.dto.ShipmentView;
import com.example.javaservice.shipment.application.port.ShipmentRepository;
import com.example.javaservice.shipment.domain.Shipment;
import org.springframework.stereotype.Service;

@Service
public class CreateShipmentUseCase {

    private final ShipmentRepository shipmentRepository;

    public CreateShipmentUseCase(ShipmentRepository shipmentRepository) {
        this.shipmentRepository = shipmentRepository;
    }

    public ShipmentView execute(CreateShipmentCommand command) {
        shipmentRepository.findByShipmentCode(command.shipmentCode())
            .ifPresent(existing -> {
                throw new IllegalArgumentException("Shipment code already exists: " + command.shipmentCode());
            });

        Shipment shipment = Shipment.createDraft(
            command.shipmentCode(),
            command.origin(),
            command.destination(),
            command.plannedDate()
        );

        Shipment saved = shipmentRepository.save(shipment);
        return new ShipmentView(
            saved.getId(),
            saved.getShipmentCode(),
            saved.getOrigin(),
            saved.getDestination(),
            saved.getPlannedDate(),
            saved.getStatus(),
            saved.getCreatedAt()
        );
    }
}
