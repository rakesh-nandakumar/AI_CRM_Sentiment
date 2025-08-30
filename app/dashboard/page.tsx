"use client";

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts';
import { AlertTriangle, TrendingUp, TrendingDown, MessageSquare, Users, Play, Square } from 'lucide-react';
import { useToast } from '@/hooks/use-toast';
import io from 'socket.io-client';

interface User {
  id: number;
  email: string;
  product_name: string;
}

interface Post {
  id: number;
  tweet_id: string;
  author_handle: string;
  text: string;
  lang: string;
  translated_text?: string;
  sentiment_label: 'POS' | 'NEG';
  sentiment_prob: number;
  created_at: string;
}

interface Stats {
  total_posts: number;
  positive_posts: number;
  negative_posts: number;
  positive_percentage: number;
  negative_percentage: number;
}

interface Contact {
  handle: string;
  platform_user_id: string;
  total: number;
  pos: number;
  neg: number;
  last_sentiment: string;
  last_prob: number;
}

export default function Dashboard() {
  const [user, setUser] = useState<User | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [posts, setPosts] = useState<Post[]>([]);
  const [timeseries, setTimeseries] = useState<any[]>([]);
  const [topContacts, setTopContacts] = useState<{top_promoters: Contact[], top_detractors: Contact[]}>({ top_promoters: [], top_detractors: [] });
  const [streamActive, setStreamActive] = useState(false);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [socket, setSocket] = useState<any>(null);
  const router = useRouter();
  const { toast } = useToast();

  useEffect(() => {
    const token = localStorage.getItem('token');
    const userData = localStorage.getItem('user');
    
    if (!token || !userData) {
      router.push('/');
      return;
    }

    setUser(JSON.parse(userData));
    
    // Initialize Socket.IO
    const newSocket = io('http://localhost:5000', {
      auth: { token }
    });

    newSocket.on('connect', () => {
      console.log('Connected to WebSocket');
    });

    newSocket.on('new_post', (postData) => {
      setPosts(prev => [postData, ...prev.slice(0, 49)]); // Keep last 50 posts
      loadStats(); // Refresh stats
    });

    newSocket.on('alert', (alertData) => {
      setAlerts(prev => [{ ...alertData, id: Date.now() }, ...prev]);
      toast({
        title: "Alert!",
        description: alertData.message,
        variant: "destructive"
      });
    });

    setSocket(newSocket);

    // Load initial data
    loadStats();
    loadPosts();
    loadTimeseries();
    loadContacts();
    checkStreamStatus();

    return () => {
      if (newSocket) newSocket.disconnect();
    };
  }, []);

  const apiCall = async (url: string, options: RequestInit = {}) => {
    const token = localStorage.getItem('token');
    const response = await fetch(`http://localhost:5000${url}`, {
      ...options,
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json',
        ...options.headers
      }
    });

    if (response.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      router.push('/');
      return null;
    }

    return response.json();
  };

  const loadStats = async () => {
    const data = await apiCall('/stats/summary');
    if (data) setStats(data);
  };

  const loadPosts = async () => {
    const data = await apiCall('/posts/latest?per_page=20');
    if (data) setPosts(data.posts);
  };

  const loadTimeseries = async () => {
    const data = await apiCall('/stats/timeseries');
    if (data) setTimeseries(data.timeseries);
  };

  const loadContacts = async () => {
    const data = await apiCall('/stats/contacts/top');
    if (data) setTopContacts(data);
  };

  const checkStreamStatus = async () => {
    const data = await apiCall('/stream/status');
    if (data) setStreamActive(data.active);
  };

  const toggleStream = async () => {
    const endpoint = streamActive ? '/stream/stop' : '/stream/start';
    const data = await apiCall(endpoint, { method: 'POST' });
    
    if (data) {
      setStreamActive(!streamActive);
      toast({
        title: streamActive ? "Stream Stopped" : "Stream Started",
        description: streamActive ? "Real-time monitoring stopped" : "Now monitoring your hashtags in real-time"
      });
    }
  };

  const dismissAlert = (alertId: number) => {
    setAlerts(prev => prev.filter(alert => alert.id !== alertId));
  };

  if (!user || !stats) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{user.product_name} Dashboard</h1>
            <p className="text-gray-600">Social Listening & CRM</p>
          </div>
          <div className="flex items-center gap-4">
            <Button
              onClick={toggleStream}
              variant={streamActive ? "destructive" : "default"}
              className="flex items-center gap-2"
            >
              {streamActive ? <Square className="w-4 h-4" /> : <Play className="w-4 h-4" />}
              {streamActive ? 'Stop Monitoring' : 'Start Monitoring'}
            </Button>
            <Button variant="outline" onClick={() => router.push('/profile')}>
              Profile
            </Button>
          </div>
        </div>
      </div>

      {/* Alerts */}
      {alerts.length > 0 && (
        <div className="px-6 py-4 space-y-2">
          {alerts.map((alert) => (
            <Alert key={alert.id} variant="destructive">
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription className="flex justify-between items-center">
                <span>{alert.message}</span>
                <Button variant="ghost" size="sm" onClick={() => dismissAlert(alert.id)}>
                  ×
                </Button>
              </AlertDescription>
            </Alert>
          ))}
        </div>
      )}

      <div className="px-6 py-6">
        {/* KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Total Posts</CardTitle>
              <MessageSquare className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.total_posts.toLocaleString()}</div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Positive Sentiment</CardTitle>
              <TrendingUp className="h-4 w-4 text-green-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-green-600">{stats.positive_percentage}%</div>
              <p className="text-xs text-muted-foreground">
                {stats.positive_posts} positive posts
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Negative Sentiment</CardTitle>
              <TrendingDown className="h-4 w-4 text-red-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-red-600">{stats.negative_percentage}%</div>
              <p className="text-xs text-muted-foreground">
                {stats.negative_posts} negative posts
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Stream Status</CardTitle>
              <div className={`h-3 w-3 rounded-full ${streamActive ? 'bg-green-500' : 'bg-gray-400'}`}></div>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{streamActive ? 'Active' : 'Inactive'}</div>
              <p className="text-xs text-muted-foreground">
                Real-time monitoring
              </p>
            </CardContent>
          </Card>
        </div>

        <Tabs defaultValue="overview" className="space-y-6">
          <TabsList>
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="posts">Latest Posts</TabsTrigger>
            <TabsTrigger value="contacts">Top Contacts</TabsTrigger>
          </TabsList>

          <TabsContent value="overview" className="space-y-6">
            {/* 24h Time Series Chart */}
            <Card>
              <CardHeader>
                <CardTitle>24 Hour Sentiment Trend</CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={timeseries}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis 
                      dataKey="hour" 
                      tickFormatter={(value) => new Date(value).getHours() + ':00'}
                    />
                    <YAxis />
                    <Tooltip 
                      labelFormatter={(value) => new Date(value).toLocaleTimeString()}
                    />
                    <Line 
                      type="monotone" 
                      dataKey="positive" 
                      stroke="#10b981" 
                      strokeWidth={2}
                      name="Positive"
                    />
                    <Line 
                      type="monotone" 
                      dataKey="negative" 
                      stroke="#ef4444" 
                      strokeWidth={2}
                      name="Negative"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="posts" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Latest Posts</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {posts.map((post) => (
                    <div key={post.id} className="border-b border-gray-200 pb-4 last:border-b-0">
                      <div className="flex justify-between items-start mb-2">
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-blue-600">{post.author_handle}</span>
                          {post.lang !== 'en' && (
                            <Badge variant="secondary">{post.lang.toUpperCase()}</Badge>
                          )}
                          {post.translated_text && (
                            <Badge variant="outline">Translated</Badge>
                          )}
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge 
                            variant={post.sentiment_label === 'POS' ? 'default' : 'destructive'}
                            className={post.sentiment_label === 'POS' ? 'bg-green-600' : ''}
                          >
                            {post.sentiment_label} {(post.sentiment_prob * 100).toFixed(0)}%
                          </Badge>
                          <span className="text-sm text-gray-500">
                            {new Date(post.created_at).toLocaleTimeString()}
                          </span>
                        </div>
                      </div>
                      <p className="text-gray-800 mb-1">{post.text}</p>
                      {post.translated_text && (
                        <p className="text-gray-600 text-sm italic">
                          Translation: {post.translated_text}
                        </p>
                      )}
                    </div>
                  ))}
                  {posts.length === 0 && (
                    <p className="text-center text-gray-500 py-8">
                      No posts yet. Start monitoring to see real-time data.
                    </p>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="contacts" className="space-y-6">
            <div className="grid md:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle className="text-green-600">Top Promoters</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {topContacts.top_promoters.map((contact, index) => (
                      <div key={contact.platform_user_id} className="flex justify-between items-center">
                        <div>
                          <p className="font-medium">{contact.handle}</p>
                          <p className="text-sm text-gray-500">
                            {contact.total} posts • {contact.pos} positive
                          </p>
                        </div>
                        <Badge variant="default" className="bg-green-600">
                          {contact.pos}/{contact.total}
                        </Badge>
                      </div>
                    ))}
                    {topContacts.top_promoters.length === 0 && (
                      <p className="text-center text-gray-500">No promoters yet</p>
                    )}
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-red-600">Top Detractors</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {topContacts.top_detractors.map((contact, index) => (
                      <div key={contact.platform_user_id} className="flex justify-between items-center">
                        <div>
                          <p className="font-medium">{contact.handle}</p>
                          <p className="text-sm text-gray-500">
                            {contact.total} posts • {contact.neg} negative
                          </p>
                        </div>
                        <Badge variant="destructive">
                          {contact.neg}/{contact.total}
                        </Badge>
                      </div>
                    ))}
                    {topContacts.top_detractors.length === 0 && (
                      <p className="text-center text-gray-500">No detractors yet</p>
                    )}
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}