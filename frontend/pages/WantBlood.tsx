import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Droplets, Heart, MapPin, PhoneCall, Search, UserPlus } from 'lucide-react';
import { MapContainer, Marker, Polyline, Popup, TileLayer } from 'react-leaflet';
import L, { type LatLngTuple } from 'leaflet';
import 'leaflet/dist/leaflet.css';
import userIconImg from '../src/assets/userRed.png';

type NominatimSuggestion = {
  display_name: string;
  lat: string;
  lon: string;
};

type Donor = {
  name: string;
  blood: string;
  position: LatLngTuple;
  distance?: number;
};

const BLOOD_GROUPS = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'];

const donors: Donor[] = Array.from({ length: 50 }, (_, i) => {
  const lat = 27.65 + Math.random() * 0.1;
  const lon = 85.28 + Math.random() * 0.1;
  const blood = BLOOD_GROUPS[Math.floor(Math.random() * BLOOD_GROUPS.length)];

  return {
    name: `Donor ${i + 1}`,
    blood,
    position: [lat, lon],
  };
});

const donorIcon = L.icon({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
});

const userIcon = L.icon({
  iconUrl: userIconImg,
  iconSize: [32, 32],
  iconAnchor: [16, 32],
  popupAnchor: [0, -32],
});

const getDistance = (lat1: number, lon1: number, lat2: number, lon2: number): number => {
  const R = 6371;
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;

  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLon / 2) *
      Math.sin(dLon / 2);

  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
};

const filterNearestDonors = (lat: number, lon: number, bloodGroup: string): Donor[] => {
  return donors
    .filter((d) => bloodGroup === '' || d.blood === bloodGroup)
    .map((d) => ({
      ...d,
      distance: getDistance(lat, lon, d.position[0], d.position[1]),
    }))
    .sort((a, b) => (a.distance ?? 0) - (b.distance ?? 0))
    .slice(0, 10);
};

export const WantBlood: React.FC = () => {
  const [userPosition, setUserPosition] = useState<LatLngTuple | null>(null);
  const [bloodGroup, setBloodGroup] = useState('');
  const [location, setLocation] = useState('');
  const [suggestions, setSuggestions] = useState<NominatimSuggestion[]>([]);
  const [selectedDonor, setSelectedDonor] = useState<Donor | null>(null);
  const [filteredDonors, setFilteredDonors] = useState<Donor[]>([]);
  const [activeIndex, setActiveIndex] = useState(0);
  const [isSearching, setIsSearching] = useState(false);

  const searchTimeoutRef = useRef<number | undefined>(undefined);

  const typedText =
    "Your contribution matters. You can make a difference in someone's life by donating blood. Join our community of donors today!";

  useEffect(() => {
    const currentChar = typedText[activeIndex];
    let delay = 12 + Math.random() * 55;

    if (currentChar === ' ') delay = 120;
    if (currentChar === '.') delay = 280;
    if (currentChar === ',') delay = 170;

    const timeoutId = window.setTimeout(() => {
      setActiveIndex((prev) => (prev >= typedText.length ? 0 : prev + 1));
    }, delay);

    return () => window.clearTimeout(timeoutId);
  }, [activeIndex, typedText]);

  const fetchSuggestions = (value: string) => {
    if (searchTimeoutRef.current) {
      window.clearTimeout(searchTimeoutRef.current);
    }

    searchTimeoutRef.current = window.setTimeout(async () => {
      try {
        const response = await fetch(
          `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(value)}&addressdetails=1&limit=10`,
        );
        const data = (await response.json()) as NominatimSuggestion[];
        setSuggestions(data);
      } catch {
        setSuggestions([]);
      }
    }, 400);
  };

  const handleLocationChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setLocation(value);

    if (value.trim().length < 3) {
      setSuggestions([]);
      return;
    }

    fetchSuggestions(value);
  };

  const handleSearch = async () => {
    if (!location.trim()) {
      window.alert('Enter location');
      return;
    }

    setIsSearching(true);
    setSelectedDonor(null);

    try {
      const response = await fetch(
        `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(location.trim())}`,
      );
      const data = (await response.json()) as NominatimSuggestion[];

      if (!data.length) {
        window.alert('Location not found');
        setIsSearching(false);
        return;
      }

      const lat = parseFloat(data[0].lat);
      const lon = parseFloat(data[0].lon);
      const userLoc: LatLngTuple = [lat, lon];

      setUserPosition(userLoc);
      setFilteredDonors(filterNearestDonors(lat, lon, bloodGroup));
    } catch {
      window.alert('Unable to search donors right now. Please try again.');
    } finally {
      setIsSearching(false);
    }
  };

  const typedChars = useMemo(() => {
    return typedText.split('').map((char, index) => ({
      char,
      done: index < activeIndex,
    }));
  }, [activeIndex, typedText]);

  return (
    <div className="bg-[#fff7f8]">
      <section className="border-b border-red-100 bg-gradient-to-r from-[#fff4f4] via-[#fff7f8] to-[#ffe8ec]">
        <div className="mx-auto grid w-full max-w-7xl gap-10 px-4 py-14 sm:px-6 lg:grid-cols-2 lg:items-center lg:px-8 lg:py-20">
          <div>
            <span className="inline-flex items-center rounded-full border border-red-200 bg-red-100 px-3 py-1 text-xs font-semibold uppercase tracking-[0.14em] text-red-500">
              Every Drop Counts
            </span>

            <h1 className="mt-5 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl lg:text-6xl">
              Donate Blood,
              <span className="block text-red-500">Save Lives</span>
            </h1>

            <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-600 sm:text-lg">
              {typedChars.map(({ char, done }, index) => (
                <span key={`${char}-${index}`} className={done ? 'text-slate-700 transition-colors duration-300' : 'text-slate-300'}>
                  {char}
                </span>
              ))}
            </p>

            <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center">
              <a
                href="#find-donors"
                className="inline-flex cursor-pointer items-center justify-center rounded-lg bg-red-500 px-5 py-3 text-sm font-semibold text-white transition-colors duration-200 hover:bg-red-600"
              >
                Become a Donor
              </a>
              <a
                href="#find-donors"
                className="inline-flex cursor-pointer items-center justify-center rounded-lg border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-700 transition-colors duration-200 hover:border-red-300 hover:text-red-600"
              >
                Find Donors
              </a>
            </div>
          </div>

          <div className="rounded-2xl border border-red-100 bg-white p-6 shadow-sm sm:p-7">
            <h2 className="text-2xl font-semibold text-slate-900">Emergency Donor Finder</h2>
            <p className="mt-2 text-sm text-slate-600">
              Search by blood group and location to find the nearest available donors around you.
            </p>

            <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="rounded-xl bg-red-50 p-4">
                <p className="text-xs uppercase tracking-wide text-red-500">Coverage</p>
                <p className="mt-1 text-xl font-semibold text-slate-900">Kathmandu Valley</p>
              </div>
              <div className="rounded-xl bg-red-50 p-4">
                <p className="text-xs uppercase tracking-wide text-red-500">Nearby Results</p>
                <p className="mt-1 text-xl font-semibold text-slate-900">Top 10 Donors</p>
              </div>
            </div>

            <p className="mt-4 text-xs text-slate-500">
              Powered by OpenStreetMap + Nominatim geocoding, aligned to the reference blood donation flow.
            </p>
          </div>
        </div>
      </section>

      <section id="find-donors" className="mx-auto w-full max-w-7xl px-4 py-12 sm:px-6 lg:px-8 lg:py-16">
        <div className="grid overflow-hidden rounded-2xl border border-red-100 bg-white shadow-sm lg:grid-cols-2">
          <div className="border-b border-red-100 p-6 lg:border-b-0 lg:border-r lg:p-8">
            <h2 className="text-2xl font-bold text-slate-900">Find Blood Donors</h2>
            <p className="mt-2 text-sm text-slate-600">Select blood group and location to find the nearest donor matches.</p>

            <div className="mt-6 space-y-4">
              <label className="block">
                <span className="mb-2 block text-sm font-medium text-slate-700">Blood Group</span>
                <select
                  className="w-full rounded-lg border border-red-100 px-3 py-3 text-slate-800 shadow-sm focus:border-red-400 focus:outline-none"
                  value={bloodGroup}
                  onChange={(e) => setBloodGroup(e.target.value)}
                >
                  <option value="">Select Blood Group</option>
                  {BLOOD_GROUPS.map((bg) => (
                    <option key={bg} value={bg}>
                      {bg}
                    </option>
                  ))}
                </select>
              </label>

              <label className="block">
                <span className="mb-2 block text-sm font-medium text-slate-700">Location</span>
                <div className="relative">
                  <input
                    type="text"
                    placeholder="Enter location"
                    value={location}
                    onChange={handleLocationChange}
                    className="w-full rounded-lg border border-red-100 px-3 py-3 pr-10 text-slate-800 shadow-sm focus:border-red-400 focus:outline-none"
                  />
                  <MapPin className="pointer-events-none absolute right-3 top-3 h-5 w-5 text-red-400" />

                  {suggestions.length > 0 && (
                    <div className="absolute z-30 mt-1 max-h-48 w-full overflow-y-auto rounded-lg border border-red-100 bg-white shadow-lg">
                      {suggestions.map((suggestion, index) => (
                        <button
                          key={`${suggestion.display_name}-${index}`}
                          type="button"
                          className="block w-full cursor-pointer px-3 py-2 text-left text-sm text-slate-700 transition-colors duration-200 hover:bg-red-50"
                          onClick={() => {
                            const lat = parseFloat(suggestion.lat);
                            const lon = parseFloat(suggestion.lon);

                            setLocation(suggestion.display_name);
                            setSuggestions([]);

                            const userLoc: LatLngTuple = [lat, lon];
                            setUserPosition(userLoc);
                            setSelectedDonor(null);
                            setFilteredDonors(filterNearestDonors(lat, lon, bloodGroup));
                          }}
                        >
                          {suggestion.display_name}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </label>

              <button
                onClick={handleSearch}
                className="inline-flex w-full cursor-pointer items-center justify-center rounded-lg bg-red-500 px-4 py-3 text-sm font-semibold text-white transition-colors duration-200 hover:bg-red-600 disabled:cursor-not-allowed disabled:bg-red-300"
                disabled={isSearching}
              >
                <Search className="mr-2 h-4 w-4" />
                {isSearching ? 'Searching...' : 'Find Donor'}
              </button>
            </div>
          </div>

          <div className="h-[480px] lg:h-auto">
            <MapContainer
              center={userPosition ?? [27.7172, 85.324]}
              zoom={13}
              className="h-full w-full"
              key={userPosition ? userPosition.join(',') : 'default'}
              scrollWheelZoom
            >
              <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />

              {userPosition && (
                <Marker position={userPosition} icon={userIcon}>
                  <Popup>You are here</Popup>
                </Marker>
              )}

              {filteredDonors.map((donor, idx) => (
                <Marker
                  key={`${donor.name}-${idx}`}
                  position={donor.position}
                  icon={donorIcon}
                  eventHandlers={{ click: () => setSelectedDonor(donor) }}
                >
                  <Popup>
                    <div className="flex min-w-40 flex-col gap-1 text-sm">
                      <span className="font-semibold text-slate-900">{donor.name}</span>
                      <span>Blood Group: {donor.blood}</span>
                      <span>Distance: {(donor.distance ?? 0).toFixed(2)} km</span>
                      <button
                        onClick={() => window.alert('Calling: 9863524175')}
                        className="mt-1 inline-flex cursor-pointer items-center justify-center rounded bg-red-500 px-3 py-1 text-xs font-semibold text-white transition-colors duration-200 hover:bg-red-600"
                      >
                        <PhoneCall className="mr-1 h-3.5 w-3.5" />
                        Call
                      </button>
                    </div>
                  </Popup>
                </Marker>
              ))}

              {selectedDonor && userPosition && <Polyline positions={[userPosition, selectedDonor.position]} color="red" />}
            </MapContainer>
          </div>
        </div>
      </section>

      <section className="border-y border-red-100 bg-gradient-to-r from-red-50 via-red-100 to-red-200">
        <div className="mx-auto w-full max-w-7xl px-4 py-12 sm:px-6 lg:px-8 lg:py-16">
          <div className="text-center">
            <h2 className="text-3xl font-bold text-red-600 sm:text-4xl">How It Works</h2>
            <p className="mt-2 text-red-500">Saving a life is simpler than you think. Follow these easy steps.</p>
          </div>

          <div className="mt-10 grid grid-cols-1 gap-5 sm:grid-cols-3">
            <article className="rounded-2xl border border-red-100 bg-white p-6 text-center shadow-sm">
              <div className="mx-auto inline-flex h-14 w-14 items-center justify-center rounded-full bg-red-50">
                <UserPlus className="h-7 w-7 text-red-500" />
              </div>
              <h3 className="mt-4 text-lg font-semibold text-red-600">1. Register</h3>
              <p className="mt-2 text-sm text-red-500">Create your profile with basic info and blood type quickly.</p>
            </article>

            <article className="rounded-2xl border border-red-100 bg-white p-6 text-center shadow-sm">
              <div className="mx-auto inline-flex h-14 w-14 items-center justify-center rounded-full bg-red-50">
                <Search className="h-7 w-7 text-red-500" />
              </div>
              <h3 className="mt-4 text-lg font-semibold text-red-600">2. Search or Donate</h3>
              <p className="mt-2 text-sm text-red-500">Connect with nearby donors or respond to urgent needs.</p>
            </article>

            <article className="rounded-2xl border border-red-100 bg-white p-6 text-center shadow-sm">
              <div className="mx-auto inline-flex h-14 w-14 items-center justify-center rounded-full bg-red-50">
                <Heart className="h-7 w-7 text-red-500" />
              </div>
              <h3 className="mt-4 text-lg font-semibold text-red-600">3. Save Lives</h3>
              <p className="mt-2 text-sm text-red-500">Complete donation and make a real difference today.</p>
            </article>
          </div>

          <div className="mt-8 rounded-2xl border border-red-200 bg-white/90 p-4 text-center text-sm text-slate-600 sm:p-5">
            <span className="inline-flex items-center rounded-full bg-red-50 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-red-500">
              <Droplets className="mr-1.5 h-3.5 w-3.5" />
              Community First
            </span>
            <p className="mt-3">
              This donor finder is publicly accessible and intended to reduce delays during urgent blood requirements.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
};
