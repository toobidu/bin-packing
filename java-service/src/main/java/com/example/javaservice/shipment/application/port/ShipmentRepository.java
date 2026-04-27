package com.example.javaservice.shipment.application.port;

import com.example.javaservice.shipment.domain.Shipment;

import java.util.Optional;

public interface ShipmentRepository {
    Shipment save(Shipment shipment);
    Optional<Shipment> findByShipmentCode(String shipmentCode);
}
