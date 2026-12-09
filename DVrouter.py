####################################################
# DVrouter.py
# Name:
# HUID:
#####################################################

from router import Router


class DVrouter(Router):
    """Distance vector routing protocol implementation.

    Add your own class fields and initialization code (e.g. to create forwarding table
    data structures). See the `Router` base class for docstrings of the methods to
    override.
    """

    def __init__(self, addr, heartbeat_time):
        Router.__init__(self, addr)  # Initialize base class - DO NOT REMOVE
        self.heartbeat_time = heartbeat_time
        self.last_time = 0
        # TODO
        #   add your own class fields and initialization code here
        # Routing information
        self.INFINITY = 16

        # Directly connected neighbors: port -> neighbor information
        self.neighbors = {}

        # Distance vectors received from neighbors: port -> distance vector
        self.neighbor_vectors = {}

        # This router's current distance vector
        self.distance_vector = {
            self.addr: 0
        }

        # Forwarding table: destination -> outgoing port
        self.forwarding_table = {}

        # Sequence number for our distance vector advertisements
        self.sequence_number = 0
        # Latest sequence number received from each neighbor
        self.neighbor_sequences = {}

    def handle_packet(self, port, packet):
        """Process incoming packet."""

        # Handle normal data packets (traceroute)
        if packet.is_traceroute:

            destination = packet.dst_addr

            if destination in self.forwarding_table:
                next_port = self.forwarding_table[destination]
                self.send(next_port, packet)

        # Handle routing packets
        elif packet.is_routing:

            import json

            message = json.loads(packet.content)

            sender = message["src"]
            sequence = message["sequence"]
            received_vector = message["vector"]

            # Check whether the sender is the neighbor on this port
            if port not in self.neighbors:
                return

            if sender != self.neighbors[port]["addr"]:
                return

            # Ignore old or duplicate routing packets
            last_sequence = self.neighbor_sequences.get(port, -1)

            if sequence <= last_sequence:
                return

            self.neighbor_sequences[port] = sequence

            # Update the neighbor's distance vector
            self.neighbor_vectors[port] = received_vector

            # Recompute our distance vector
            changed = self.recompute_distance_vector()

            # Broadcast only if our routing information changed
            if changed:
                self.broadcast_distance_vector()


    def handle_new_link(self, port, endpoint, cost):
        """Handle new link."""
        # TODO
        #   update the distance vector of this router
        #   update the forwarding table
        #   broadcast the distance vector of this router to neighbors
        # Save information about the new neighbor
        self.neighbors[port] = {
           "addr": endpoint,
           "cost": cost
        }

        #Initialize the neighbor's distance vector
        self.neighbor_vectors[port] = {
             endpoint: 0
         }

        # Recompute our distance vector
        self.recompute_distance_vector()

        # Broadcast our updated distance vector
        self.broadcast_distance_vector()



    def recompute_distance_vector(self):
        """Recompute the distance vector using Bellman-Ford."""

        new_distance_vector = {
            self.addr: 0
        }

        new_forwarding_table = {}

        # Collect all destinations known by this router and its neighbors
        destinations = {self.addr}

        for port, neighbor_info in self.neighbors.items():
            destinations.add(neighbor_info["addr"])

        for neighbor_vector in self.neighbor_vectors.values():
            destinations.update(neighbor_vector.keys())

        # Calculate the shortest distance to each destination
        for destination in destinations:
            if destination == self.addr:
                continue

            best_cost = self.INFINITY
            best_port = None

            for port, neighbor_info in self.neighbors.items():
                link_cost = neighbor_info["cost"]

                neighbor_vector = self.neighbor_vectors.get(port, {})

                neighbor_cost = neighbor_vector.get(
                    destination, self.INFINITY
                )

                total_cost = link_cost + neighbor_cost

                if total_cost < best_cost:
                    best_cost = total_cost
                    best_port = port

            if best_cost < self.INFINITY:
                new_distance_vector[destination] = best_cost
                new_forwarding_table[destination] = best_port

        changed = (
            new_distance_vector != self.distance_vector
            or new_forwarding_table != self.forwarding_table
        )

        self.distance_vector = new_distance_vector
        self.forwarding_table = new_forwarding_table

        return changed



    def broadcast_distance_vector(self):
        """Broadcast our distance vector using poisoned reverse."""

        import json
        from packet import Packet

        self.sequence_number += 1

        for port, neighbor_info in self.neighbors.items():

            # Create a separate vector for each neighbor
            advertised_vector = self.distance_vector.copy()

            # Apply poisoned reverse
            for destination, next_port in self.forwarding_table.items():
                if next_port == port:
                    advertised_vector[destination] = self.INFINITY

            message = {
                "src": self.addr,
                "sequence": self.sequence_number,
                "vector": advertised_vector
            }

            content = json.dumps(message)

            packet = Packet(
                Packet.ROUTING,
                self.addr,
                neighbor_info["addr"],
                content
            )

            self.send(port, packet)



    def handle_remove_link(self, port):
        """Handle removed link."""
        # TODO
        #   update the distance vector of this router
        #   update the forwarding table
        #   broadcast the distance vector of this router to neighbors
         # Remove the neighbor information
        if port in self.neighbors:
            del self.neighbors[port]

        # Remove the neighbor's distance vector
        if port in self.neighbor_vectors:
            del self.neighbor_vectors[port]

        if port in self.neighbor_sequences:
            del self.neighbor_sequences[port]

        # Recompute our distance vector
        self.recompute_distance_vector()

        # Broadcast our updated distance vector
        self.broadcast_distance_vector()

    def handle_time(self, time_ms):
        """Handle current time."""
        if time_ms - self.last_time >= self.heartbeat_time:
            self.last_time = time_ms
            # TODO
            #   broadcast the distance vector of this router to neighbors
            self.broadcast_distance_vector()

    def __repr__(self):
        """Representation for debugging in the network visualizer."""
        # TODO
        #   NOTE This method is for your own convenience and will not be graded
        return f"DVrouter(addr={self.addr})"
