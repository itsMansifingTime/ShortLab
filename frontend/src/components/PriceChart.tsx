import {
  CandlestickSeries,
  ColorType,
  CrosshairMode,
  HistogramSeries,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type CandlestickData,
  type HistogramData,
  type Time,
} from 'lightweight-charts'
import { useEffect, useRef } from 'react'
import type { Bar } from '../lib/types'

interface Props {
  bars: Bar[]
  symbol: string
}

export function PriceChart({ bars, symbol }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const chartRef = useRef<IChartApi | null>(null)
  const candleRef = useRef<ISeriesApi<'Candlestick'> | null>(null)
  const volumeRef = useRef<ISeriesApi<'Histogram'> | null>(null)

  useEffect(() => {
    const el = containerRef.current
    if (!el) return

    const chart = createChart(el, {
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: 'transparent' },
        textColor: '#66726a',
        fontFamily: 'JetBrains Mono, monospace',
        fontSize: 11,
      },
      grid: {
        vertLines: { color: 'rgba(194, 203, 195, 0.55)' },
        horzLines: { color: 'rgba(194, 203, 195, 0.55)' },
      },
      crosshair: {
        mode: CrosshairMode.Normal,
        vertLine: { color: 'rgba(30, 90, 76, 0.45)', labelBackgroundColor: '#1e5a4c' },
        horzLine: { color: 'rgba(30, 90, 76, 0.45)', labelBackgroundColor: '#1e5a4c' },
      },
      rightPriceScale: {
        borderColor: '#c2cbc3',
        scaleMargins: { top: 0.08, bottom: 0.22 },
      },
      timeScale: {
        borderColor: '#c2cbc3',
        timeVisible: true,
        secondsVisible: false,
      },
    })

    const candles = chart.addSeries(CandlestickSeries, {
      upColor: '#2a6b45',
      downColor: '#a83d36',
      borderUpColor: '#2a6b45',
      borderDownColor: '#a83d36',
      wickUpColor: '#2a6b45',
      wickDownColor: '#a83d36',
    })

    const volume = chart.addSeries(HistogramSeries, {
      priceFormat: { type: 'volume' },
      priceScaleId: 'volume',
    })
    chart.priceScale('volume').applyOptions({
      scaleMargins: { top: 0.8, bottom: 0 },
    })

    chartRef.current = chart
    candleRef.current = candles
    volumeRef.current = volume

    const onResize = () => {
      chart.applyOptions({ width: el.clientWidth, height: el.clientHeight })
    }
    window.addEventListener('resize', onResize)

    return () => {
      window.removeEventListener('resize', onResize)
      chart.remove()
      chartRef.current = null
      candleRef.current = null
      volumeRef.current = null
    }
  }, [])

  useEffect(() => {
    if (!candleRef.current || !volumeRef.current) return

    const candleData: CandlestickData<Time>[] = bars.map((b) => ({
      time: b.time as Time,
      open: b.open,
      high: b.high,
      low: b.low,
      close: b.close,
    }))

    const volumeData: HistogramData<Time>[] = bars.map((b) => ({
      time: b.time as Time,
      value: b.volume,
      color: b.close >= b.open ? 'rgba(42,107,69,0.32)' : 'rgba(168,61,54,0.32)',
    }))

    candleRef.current.setData(candleData)
    volumeRef.current.setData(volumeData)
    chartRef.current?.timeScale().fitContent()
  }, [bars, symbol])

  return (
    <div className="relative h-full w-full min-h-0">
      <div ref={containerRef} className="h-full w-full" />
      <a
        href="https://www.tradingview.com/"
        target="_blank"
        rel="noopener noreferrer"
        className="absolute bottom-2 left-2 z-10 text-[10px] text-terminal-muted/70 hover:text-terminal-muted"
      >
        Charting by TradingView
      </a>
    </div>
  )
}
