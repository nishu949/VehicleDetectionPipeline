
class LineCounter:

    def __init__(self, line_y):
        self.line_y = line_y
        self.previous_positions = {}
        self.counted_vehicles = set()

    def check_crossing(self, vehicle_id, center_y):

        direction = None

        if vehicle_id in self.counted_vehicles:
            self.previous_positions[vehicle_id] = center_y
            return None

        if vehicle_id in self.previous_positions:

            previous_y = self.previous_positions[vehicle_id]

            # Vehicle crosses from top to bottom
            if previous_y < self.line_y <= center_y:
                direction = "Down"

            # Vehicle crosses from bottom to top
            elif previous_y > self.line_y >= center_y:
                direction = "Up"

        self.previous_positions[vehicle_id] = center_y

        if direction:
            self.counted_vehicles.add(vehicle_id)
            return direction

        return None
