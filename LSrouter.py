####################################################
# LSrouter.py
# Name:
# HUID:
#####################################################

from router import Router


class LSrouter(Router):
    """Link state routing protocol implementation.

    Add your own class fields and initialization code (e.g. to create forwarding table
    data structures). See the `Router` base class for docstrings of the methods to
    override.
    """


    def handle_new_link(self, port, endpoint, cost):
        """Handle new link."""

        # Save information about the new neighbor
        self.neighbors[port] = {
            "addr": endpoint,
            "cost": cost
        }

        # Update our own link-state database
        self.lsdb[self.addr] = {
            info["addr"]: info["cost"]
            for info in self.neighbors.values()
        }

        # Recompute forwarding table
        self.recompute_forwarding_table()

        # Broadcast updated link state
        self.broadcast_link_state()

    def handle_remove_link(self, port):
        """Handle removed link."""

        # Remove the disconnected neighbor
        if port in self.neighbors:
            del self.neighbors[port]

        # Update our own link-state database
        self.lsdb[self.addr] = {
            info["addr"]: info["cost"]
            for info in self.neighbors.values()
        }

        # Recompute forwarding table
        self.recompute_forwarding_table()

        # Broadcast updated link state
        self.broadcast_link_state()


    def recompute_forwarding_table(self):
        """Compute shortest paths using Dijkstra's algorithm."""

        # Initialize distances and first-hop information
        distances = {self.addr: 0}
        first_hop = {}

        # Collect all known routers and destinations
        nodes = set(self.lsdb.keys())

        for links in self.lsdb.values():
            nodes.update(links.keys())

        unvisited = set(nodes)

        # Dijkstra's algorithm
        while unvisited:

            # Find the unvisited node with the smallest distance
            current = min(
                unvisited,
                key=lambda node: distances.get(node, float("inf"))
            )

            # Stop if remaining nodes are unreachable
            if distances.get(current, float("inf")) == float("inf"):
                break

            unvisited.remove(current)

            # Examine all outgoing links of the current node
            for neighbor, cost in self.lsdb.get(current, {}).items():

                if neighbor not in unvisited:
                    continue

                new_distance = distances[current] + cost

                if new_distance < distances.get(neighbor, float("inf")):

                    distances[neighbor] = new_distance

                    # Determine the first hop from this router
                    if current == self.addr:
                        first_hop[neighbor] = neighbor
                    else:
                        first_hop[neighbor] = first_hop[current]

        # Convert first-hop addresses into outgoing ports
        new_forwarding_table = {}

        for destination, next_hop in first_hop.items():

            for port, neighbor_info in self.neighbors.items():

                if neighbor_info["addr"] == next_hop:
                    new_forwarding_table[destination] = port
                    break

        self.forwarding_table = new_forwarding_table

    def __init__(self, addr, heartbeat_time):
       Router.__init__(self, addr)  # Initialize base class - DO NOT REMOVE

       self.heartbeat_time = heartbeat_time
       self.last_time = 0

       # Directly connected neighbors: port -> neighbor information
       self.neighbors = {}

       # Link State Database: router address -> its neighbors and costs
       self.lsdb = {
           self.addr: {}
       }

       # Latest sequence number received from each router
       self.sequence_numbers = {
           self.addr: 0
       }

       # Sequence number of this router's own link-state advertisement
       self.sequence_number = 0

       # Forwarding table: destination -> outgoing port
       self.forwarding_table = {}


    def broadcast_link_state(self):
        """Broadcast this router's link state to all neighbors."""

        import json
        from packet import Packet

        # Increase sequence number
        self.sequence_number += 1
        self.sequence_numbers[self.addr] = self.sequence_number

        # Update our own link-state information
        self.lsdb[self.addr] = {
            info["addr"]: info["cost"]
            for info in self.neighbors.values()
        }

        # Prepare the link-state advertisement
        message = {
            "src": self.addr,
            "sequence": self.sequence_number,
            "links": self.lsdb[self.addr]
        }

        # Convert message to JSON string
        content = json.dumps(message)

        # Send the advertisement to all directly connected neighbors
        for port, neighbor_info in self.neighbors.items():
            packet = Packet(
                Packet.ROUTING,
                self.addr,
                neighbor_info["addr"],
                content
            )

            self.send(port, packet)



    def handle_packet(self, port, packet):
        """Process incoming packet."""

        import json

        # Handle traceroute packets
        if packet.is_traceroute:

            destination = packet.dst_addr

            if destination in self.forwarding_table:
                next_port = self.forwarding_table[destination]
                self.send(next_port, packet)

        # Handle Link State Advertisement packets
        elif packet.is_routing:

            try:
                message = json.loads(packet.content)

                sender = message["src"]
                sequence = message["sequence"]
                received_links = message["links"]

            except (json.JSONDecodeError, KeyError, TypeError):
                return

            # Validate the LSA
            if sender != packet.src_addr:
                return

            if type(sequence) is not int or sequence < 0:
                return

            if not isinstance(received_links, dict):
                return

            # Ignore old or duplicate advertisements
            last_sequence = self.sequence_numbers.get(sender, -1)

            if sequence <= last_sequence:
                return

            # Save the latest sequence number
            self.sequence_numbers[sender] = sequence

            # Update the Link State Database
            self.lsdb[sender] = received_links

            # Recompute shortest paths
            self.recompute_forwarding_table()

            # Flood the received LSA to other neighbors
            for neighbor_port in self.neighbors:

                if neighbor_port == port:
                    continue

                self.send(neighbor_port, packet)


    def handle_time(self, time_ms):
        """Handle current time."""

        if time_ms - self.last_time >= self.heartbeat_time:

            # Update the last heartbeat time
            self.last_time = time_ms

            # Broadcast our current link state
            self.broadcast_link_state()


    def __repr__(self):
        """Representation for debugging in the network visualizer."""
        # TODO
        #   NOTE This method is for your own convenience and will not be graded
        return f"LSrouter(addr={self.addr})"
