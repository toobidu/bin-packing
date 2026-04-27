package com.example.javaservice.shipment.infrastructure.persistence;

import com.example.javaservice.shipment.application.port.ShipmentRepository;
import com.example.javaservice.shipment.domain.Shipment;
import org.springframework.stereotype.Repository;

import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

@Repository
public class InMemoryShipmentRepository implements ShipmentRepository {

    private final Map<String, Shipment> shipmentsByCode = new ConcurrentHashMap<>();

    @Override
    public Shipment save(Shipment shipment) {
        shipmentsByCode.put(shipment.getShipmentCode(), shipment);
        return shipment;
    }

    @Override
    public Optional<Shipment> findByShipmentCode(String shipmentCode) {
        return Optional.ofNullable(shipmentsByCode.get(shipmentCode));
    }
}
