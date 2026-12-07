import type { ReactNode } from "react";
import {
  createElementObject,
  createLayerComponent,
  extendContext,
  type LayerProps,
} from "@react-leaflet/core";
// leaflet.markercluster attaches itself to the global Leaflet object, so it
// must be imported after leaflet, and used through the default export.
import L from "leaflet";
import "leaflet.markercluster";
import "leaflet.markercluster/dist/MarkerCluster.css";

type Props = LayerProps & {
  children?: ReactNode;
};

// Cluster bubbles use the site's green; size grows with the count.
function createClusterIcon(cluster: L.MarkerCluster) {
  const count = cluster.getChildCount();
  const size = count < 10 ? 34 : count < 100 ? 42 : 50;

  return L.divIcon({
    html: `<span>${count}</span>`,
    className: "sighting-cluster",
    iconSize: L.point(size, size),
  });
}

// Markers rendered as children of this component are grouped into clusters
// that split apart as the user zooms in.
const MarkerClusterGroup = createLayerComponent<L.MarkerClusterGroup, Props>(
  function createMarkerClusterGroup(props, context) {
    // Children are rendered by react-leaflet, not passed to Leaflet.
    // eslint-disable-next-line @typescript-eslint/no-unused-vars
    const { children, ...options } = props;

    const group = L.markerClusterGroup({
      showCoverageOnHover: false,
      spiderfyOnMaxZoom: true,
      maxClusterRadius: 50,
      iconCreateFunction: createClusterIcon,
      ...options,
    });

    return createElementObject(
      group,
      extendContext(context, { layerContainer: group })
    );
  }
);

export default MarkerClusterGroup;
