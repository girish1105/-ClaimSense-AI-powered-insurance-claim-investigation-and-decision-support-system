class ClaimClassifier:

    def classify(self, description: str) -> str:

        description = description.lower()

        water_keywords = [
            "flood",
            "water",
            "rain",
            "engine damage"
        ]

        third_party_keywords = [
            "another vehicle",
            "another car",
            "third party",
            "traffic signal",
            "collision with another",
        ]

        own_damage_keywords = [
            "bumper",
            "parking lot",
            "roadside barrier",
            "own vehicle"
        ]

        accident_keywords = [
            "collision",
            "accident",
            "crash"
        ]

        for keyword in water_keywords:
            if keyword in description:
                return "WATER_DAMAGE"

        for keyword in third_party_keywords:
            if keyword in description:
                return "THIRD_PARTY_DAMAGE"

        for keyword in own_damage_keywords:
            if keyword in description:
                return "OWN_DAMAGE"

        for keyword in accident_keywords:
            if keyword in description:
                return "ACCIDENTAL_DAMAGE"

        return "UNCLEAR_INFORMATION"